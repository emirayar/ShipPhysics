"""V02 physical world. Global metre coordinates, continuous hierarchical fields.
The lattice mesher and noise kernels are numerical utilities, not the v01 world layout.
"""
import sys
from pathlib import Path
import numpy as np
from kernel import World as Kernel,Config,sat,smooth,BIOMES

class World(Kernel):
    def __init__(self,config=None):
        self.c=config or Config();r=np.random.default_rng(self.c.seed)
        self.offset=r.uniform(-900,900,(3,3));self.faults=[];self.hydro=[];self.caves=[]
        # Two sinuous plate boundaries with linked splay faults, geographically clustered.
        junction=r.uniform(-1100,1100,2);self.hub=junction
        for k in range(3):
            a=k*2.1+r.uniform(-.15,.15);t=np.linspace(-1,1,23)
            direction=np.array([np.cos(a),np.sin(a)]);side=np.array([-direction[1],direction[0]])
            path=junction+t[:,None]*7700*direction+(np.sin(t*6)*470+np.sin(t*17)*110)[:,None]*side
            self.faults.append((path,k!=2,180 if k!=2 else 100))
            for j in [7,13]:
                t2=np.linspace(0,1,8);b=a+(.8 if j==7 else -.6)
                branch=path[j]+t2[:,None]*2900*np.array([np.cos(b),np.sin(b)])+np.sin(t2*9)[:,None]*np.array([-np.sin(b),np.cos(b)])*140
                self.faults.append((branch,j==7,90))
        for idx in [0,4,7]:
            path=self.faults[idx][0];center=path[len(path)//2]+r.normal(0,120,2)
            for _ in range(4):self.hydro.append((float(center[0]+r.normal(0,140)),float(center[1]+r.normal(0,140)),float(r.uniform(130,280))))
        for k,(path,surface,width) in enumerate(self.faults):
            for j in range(2,len(path)-2,4):
                p=path[j];q=path[j+2];d=r.uniform(480,1180);radius=r.uniform(60,210)
                a=np.array([*p,-d]);b=np.array([*q,-d+r.uniform(-220,220)]);mid=(a+b)/2+np.array([150,-120,80])
                self.caves.extend([(a,mid,radius),(mid,b,radius*.7),(mid,mid+np.array([-260,180,0]),radius*.5)])
                if j==2:self.caves.append((a,np.array([p[0]+180,p[1]-130,30 if surface else -1850]),radius*.6))
        for hx,hy,hr in self.hydro[::4]:
            d=float(self.floor(hx,hy));p=np.array([hx,hy,-d-120]);self.caves.append((p,p+np.array([550,-240,410]),300))
        self.landmarks=[{'type':'Tectonic cathedral','position':self.caves[0][0].tolist()},
                       {'type':'Hydrothermal mineral garden','position':[self.hydro[0][0],self.hydro[0][1],-float(self.floor(*self.hydro[0][:2]))]}]

    def upper(self,x,y):
        # Glacially scoured ridges aligned with ice flow; calm sediment basins between them.
        broad=self.noise(x,y,scale=1450)
        ridge=np.abs(np.sin((np.asarray(x)+310*self.noise(x,y,scale=850))/330+np.asarray(y)/2100))
        return 65+145*broad+75*ridge**3+22*self.noise(x,y,scale=130,channel=1)+2.5*self.noise(x,y,scale=11,channel=2)

    def underside(self,x,y):
        # Massive roots and arches, 500-1450 m thick instead of a flat parallel ceiling.
        folding=self.noise(x,y,scale=850)
        return 700+760*folding+170*np.abs(np.sin(np.asarray(x)/700+np.asarray(y)/1400))

    def floor(self,x,y):
        x=np.asarray(x);y=np.asarray(y)
        bend=470*np.sin(y/1700+self.offset[0,0])+170*np.sin(y/490)
        trench=np.exp(-((x-1450-.24*y-bend)/620)**2)
        canyon=np.exp(-((x+1850+470*np.sin(y/1200))/650)**2)
        ridged=(1-np.abs(2*self.noise(x,y,scale=720,channel=1)-1))**3
        # Shelved fault scarps; terraces rather than high-frequency noise everywhere.
        tn=self.noise(x,y,scale=2100);terrace=sum(smooth(i/5-.025,i/5+.025,tn) for i in range(1,5))/5
        macro=2050+750*self.noise(x,y,scale=2600)+340*ridged+180*terrace
        meso=70*self.noise(x,y,scale=170,channel=1)+9*self.noise(x,y,scale=22,channel=2)
        hydro=self.hydro_mask(x,y)
        vents=hydro*90*smooth(.58,.83,self.noise(x,y,scale=35,channel=2))
        return np.minimum(6050,macro+2900*trench+1200*canyon+meso-vents)

    def field(self,p):
        x,y,z=p.T;d=-z
        solid=np.minimum(np.maximum(self.upper(x,y)-d,d-self.underside(x,y)),self.floor(x,y)-d)
        # Wide tectonic openings connect the upper shelf with huge lower water volumes.
        deep=self.fault(x,y);shallow=self.fault(x,y,False)
        fm=shallow+(deep-shallow)*smooth(300,700,d)
        aperture=(fm-(.74+.09*np.sin(d/170+x/430)))*1400
        solid=np.maximum(solid,np.minimum(aperture,1800-d))
        for a,b,r in self.caves:
            r*=self.c.cave_density
            if r<=0:continue
            sel=np.all((p>=np.minimum(a,b)-r*1.4)&(p<=np.maximum(a,b)+r*1.4),axis=1)
            if not np.any(sel):continue
            q=p[sel];ab=b-a;t=sat((q-a)@ab/np.dot(ab,ab));dist=np.linalg.norm(q-a-t[:,None]*ab,axis=1)
            deform=22*(self.noise(q[:,0],q[:,1],q[:,2],70,1)-.5)
            solid[sel]=np.maximum(solid[sel],r-dist+deform)
        return solid

    def masks(self,p,n):
        x,y,z=p.T;d=-z;lower=smooth(1400,1750,d);up=sat(n[:,2]);slope=1-np.abs(n[:,2])
        fault=self.fault(x,y);hydro=self.hydro_mask(x,y)*lower
        rock=sat(.22+.7*self.noise(x,y,z,180,1)+.2*slope)
        activity=sat((.13+.55*fault+.5*hydro)*self.c.geological_activity)
        # Truly separate macro reserve, meso habitat patches and micro clumps.
        reserve=smooth(.31,.65,self.noise(x,y,scale=1350))
        patch=smooth(.26,.7,self.noise(x,y,z,45,1));clump=smooth(.24,.72,self.noise(x,y,z,5,2))
        life=(.045+.955*lower)*(.12+.88*reserve)*patch*(.3+.7*clump)*(.5+.5*activity)*self.c.biome_density
        life=sat(life)
        temperature=.14+.4*lower+.46*hydro
        ner=sat((.025+.975*lower)*activity*(.05+.95*fault)*rock*temperature*(.12+.88*hydro)*(.4+.6*self.noise(x,y,z,16,2))*5*self.c.neralit_density)
        # Mineral fronts track dipping, deformed bedding, not decorative independent splines.
        strain=z*.48+x*.10+y*.06+9*self.noise(x,y,z,80,1)
        vein=np.exp(-(np.sin(strain/2.8)/.22)**2)
        weights=np.column_stack([(1-lower)*(1-rock)*(1-patch*.7),(1-lower)*rock*(1-patch*.8),
            (1-lower)*patch*(1-rock)*1.8,(1-lower)*patch*rock*1.5,
            lower*patch*rock*(1-hydro),lower*patch*(1-rock)*(1-hydro),lower*ner*2,
            lower*hydro*1.6,lower*(1-patch)*up,lower*slope*1.8,lower*smooth(4400,5700,d)*2])+.000001
        weights/=weights.sum(axis=1,keepdims=True)
        colors=np.array([[.12,.16,.17],[.095,.14,.17],[.09,.14,.12],[.15,.12,.14],
                         [.105,.14,.16],[.06,.15,.16],[.16,.08,.13],[.09,.105,.12],[.105,.14,.15],[.065,.10,.13],[.04,.07,.105]])
        e=15;curv=(self.floor(x+e,y)+self.floor(x-e,y)+self.floor(x,y+e)+self.floor(x,y-e)-4*self.floor(x,y))/(e*e)
        coral=life*(.3+.7*rock)*sat(up+.25)*(.5+.5*activity)*self.c.coral_density
        plants=life*up*(1-smooth(.35,.8,slope))*(1-rock*.6)*self.c.plant_density
        out={'depth':d,'fault_density':fault,'geological_activity':activity,'hydrothermal':hydro,'temperature':temperature,
          'rock_type':rock,'slope':slope,'curvature':curv,'neralit_density':ner,'life_density':life,'negative_space':1-reserve,
          'coral_upper':coral*(1-lower),'coral_lower':coral*lower,'plants_upper':plants*(1-lower),'plants_lower':plants*lower,
          'neralit':ner*(.1+.9*vein)*sat(.3+up),'rocks':(.07+.3*rock+.4*fault)*(.3+.7*clump)*self.c.rock_density,
          'vein':vein,'biome_id':weights.argmax(axis=1).astype(float),'color':weights@colors}
        for i in range(11):out['biome_'+str(i)]=weights[:,i]
        return out

    def patch(self,cx,cy,layer,size=180,step=1.5):
        u=np.arange(-size/2,size/2+step*.5,step);x,y=np.meshgrid(cx+u,cy+u,indexing='ij');x=x.ravel();y=y.ravel()
        fun=self.upper if layer=='Upper' else self.floor;d=fun(x,y)
        e=.3;dx=(fun(x+e,y)-fun(x-e,y))/(2*e);dy=(fun(x,y+e)-fun(x,y-e))/(2*e)
        n=np.column_stack([dx,dy,np.ones(len(x))]);n/=np.linalg.norm(n,axis=1,keepdims=True)
        v=np.column_stack([x,y,-d]);l=len(u);i,j=np.meshgrid(np.arange(l-1),np.arange(l-1),indexing='ij');a=(i*l+j).ravel()
        f=np.concatenate([np.column_stack([a,a+l,a+l+1]),np.column_stack([a,a+l+1,a+1])])
        # Exclude any patch vertices inside the tectonic water void; a patch never bridges a rift.
        keep=np.all(self.field(v[f].reshape(-1,3)).reshape(-1,3)<1,axis=1);f=f[keep]
        return v,f,n,self.masks(v,n)
