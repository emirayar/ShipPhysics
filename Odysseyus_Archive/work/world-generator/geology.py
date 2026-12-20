"""Deterministic global fields and welded marching tetrahedra. Metres, Z up.
No bpy dependency; global coordinates are essential to independent cell generation.
"""
import numpy as np
from dataclasses import dataclass, asdict

BIOMES = ['Cold Sediment Fields','Glacial Rock Fields','Sparse Plant Areas',
          'Sparse Coral Areas','Deep Coral Fields','Bioluminescent Forests',
          'Mineral Gardens','Hydrothermal Zones','Abyssal Plains','Deep Canyons','Deep Trench']
COLORS = np.array([[.16,.22,.25],[.24,.30,.34],[.13,.23,.20],[.26,.23,.29],
                   [.50,.20,.23],[.13,.32,.36],[.36,.20,.34],[.35,.29,.17],
                   [.13,.18,.23],[.15,.22,.30],[.065,.10,.16]])

@dataclass
class Config:
    seed: int = 849231
    world_size: float = 10000.
    max_depth: float = 6200.
    fault_density: float = 1.
    cave_density: float = 1.
    geological_activity: float = 1.
    hydrothermal_activity: float = 1.
    biome_density: float = 1.
    coral_density: float = 1.
    plant_density: float = 1.
    rock_density: float = 1.
    neralit_density: float = 1.

def sat(x): return np.clip(x,0.,1.)
def smooth(a,b,x):
    t=sat((x-a)/(b-a)); return t*t*(3-2*t)

class World:
    def __init__(self, config=None):
        self.c=config or Config(); r=np.random.default_rng(self.c.seed)
        self.offset=r.uniform(-900,900,(3,3))
        # Branches share junctions with their parents; main systems meet in a triple junction.
        hub=r.uniform(-1300,1300,2); self.faults=[]
        for k in range(5):
            angle=k*2*np.pi/5+r.uniform(-.3,.3)
            t=np.linspace(0,1,14); perp=np.array([-np.sin(angle),np.cos(angle)])
            path=hub+t[:,None]*7600*np.array([np.cos(angle),np.sin(angle)])
            path+=np.sin(t[:,None]*12+r.uniform(0,6))*t[:,None]*perp*460
            self.faults.append((path,k%3==0,r.uniform(85,175)))
            j=int(r.integers(4,9)); a=angle+r.choice([-1,1])*.7
            u=np.linspace(0,1,7)
            branch=path[j]+u[:,None]*3200*np.array([np.cos(a),np.sin(a)])
            branch+=np.sin(u[:,None]*9)*u[:,None]*np.array([-np.sin(a),np.cos(a)])*240
            self.faults.append((branch,k%2==0,r.uniform(45,105)))
        self.hydro=[]
        for k in [0,3,6]:
            path=self.faults[k][0]; p=path[int(r.integers(2,6))]
            for _ in range(3): self.hydro.append((* (p+r.normal(0,220,2)),r.uniform(180,440)))
        # Geological cavity graph: tubes are subtracted from solid rock, never solid tunnel props.
        self.caves=[]
        for k,(path,surface,width) in enumerate(self.faults):
            for j in range(1,len(path)-2,3):
                p=path[j]; q=path[j+2]
                d=r.uniform(430,1250); radius=r.choice([38.,65.,110.,190.,290.])
                a=np.array([p[0],p[1],-d]); b=np.array([q[0],q[1],-d+r.uniform(-280,280)])
                mid=(a+b)/2+np.array([r.uniform(-230,230),r.uniform(-230,230),r.uniform(-100,100)])
                self.caves.extend([(a,mid,radius),(mid,b,radius*.72)])
                # dead-end lateral chamber
                self.caves.append((mid,mid+np.array([r.uniform(100,480),r.uniform(-350,350),80]),radius*.6))
                if j==1:
                    self.caves.append((a,np.array([p[0]+120,p[1]-60,80 if surface else -1850]),radius*.85))
        self.hub=hub
        self.landmarks=[{'type':'Giant cave','position':list(self.caves[0][0]),'radius':340},
            {'type':'Neralit garden','position':[float(self.hydro[0][0]),float(self.hydro[0][1]),0]},
            {'type':'Hydrothermal field','position':[float(self.hydro[3][0]),float(self.hydro[3][1]),0]},
            {'type':'Giant coral colony','position':[float(hub[0]+700),float(hub[1]-600),0]},
            {'type':'Deep trench','position':[1800.,-1200.,0]}]
        a=self.caves[0][0]; self.caves.append((a,a+np.array([250,100,-60]),340.))
        # Lower rock-side caverns open onto abyssal terraces and hydrothermal scarps.
        for hx,hy,hr in self.hydro[::3]:
            d=float(self.floor(hx,hy));a=np.array([hx,hy,-d-70])
            self.caves.extend([(a,a+np.array([440,150,310]),240.),(a,a+np.array([-370,80,-90]),180.)])
        for lm in self.landmarks[1:]: lm['position'][2]=-float(self.floor(*lm['position'][:2]))

    def noise(self,x,y,z=0.,scale=1000.,channel=0):
        # Smooth seeded 3D lattice value noise; no platform-dependent hash().
        o=self.offset[channel%3]; x=np.asarray(x)/scale+o[0]; y=np.asarray(y)/scale+o[1]; z=np.asarray(z)/scale+o[2]
        ix=np.floor(x); iy=np.floor(y); iz=np.floor(z)
        u=x-ix; v=y-iy; w=z-iz
        u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10); w=w*w*w*(w*(w*6-15)+10)
        result=0.
        for a in (0,1):
            for b in (0,1):
                for c in (0,1):
                    n=np.sin((ix+a)*127.1+(iy+b)*311.7+(iz+c)*74.7+self.c.seed*.013)*43758.5453
                    result+=(n-np.floor(n))*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
        return result

    def voronoi(self,x,y,scale=650):
        x=np.asarray(x)/scale+self.offset[0,0]; y=np.asarray(y)/scale+self.offset[0,1]
        ix=np.floor(x); iy=np.floor(y); d1=np.full(np.broadcast(x,y).shape,100.); d2=d1.copy()
        for a in (-1,0,1):
            for b in (-1,0,1):
                h=np.sin((ix+a)*127.1+(iy+b)*311.7+self.c.seed)*43758.5453
                g=np.sin((ix+a)*269.5+(iy+b)*183.3+self.c.seed)*43758.5453
                d=np.sqrt((ix+a+h-np.floor(h)-x)**2+(iy+b+g-np.floor(g)-y)**2)
                d2=np.minimum(d2,np.maximum(d1,d)); d1=np.minimum(d1,d)
        return d2-d1

    def fault(self,x,y,deep=True):
        out=np.zeros(np.broadcast(x,y).shape); x=np.asarray(x); y=np.asarray(y)
        for path,surface,width in self.faults:
            if not deep and not surface: continue
            dist=np.full(out.shape,1e9)
            for a,b in zip(path[:-1],path[1:]):
                ab=b-a; t=sat(((x-a[0])*ab[0]+(y-a[1])*ab[1])/np.dot(ab,ab))
                dist=np.minimum(dist,np.hypot(x-a[0]-t*ab[0],y-a[1]-t*ab[1]))
            out=np.maximum(out,np.exp(-(dist/(width*2.5))**2))
        return sat(out*self.c.fault_density)

    def hydro_mask(self,x,y):
        out=np.zeros(np.broadcast(x,y).shape)
        for a,b,r in self.hydro: out=np.maximum(out,np.exp(-((x-a)**2+(y-b)**2)/(2*r*r)))
        return sat(out*self.c.hydrothermal_activity)

    def upper(self,x,y):
        return 75+180*self.noise(x,y,scale=2100)+45*self.noise(x,y,scale=220,channel=1)+15*self.noise(x,y,scale=45,channel=2)

    def underside(self,x,y): return 1400+120*self.noise(x,y,scale=450)+65*self.noise(x,y,scale=130,channel=1)

    def floor(self,x,y):
        macro=self.noise(x,y,scale=2400); meso=self.noise(x,y,scale=420,channel=1)
        ridge=1-np.abs(2*meso-1)
        # Regional warped erosional drainage valley and oblique plate-boundary trench.
        warp=680*np.sin(np.asarray(y)/1400+self.offset[0,0])+240*np.sin(np.asarray(y)/430)
        canyon=np.exp(-((np.asarray(x)+1400-warp)/650)**2)
        trench=np.exp(-((np.asarray(x)-1800-.28*np.asarray(y)-350*np.sin(np.asarray(y)/1100+self.offset[1,0]))/520)**2)
        erosion=np.exp(-((np.asarray(x)+1400-warp)/1400)**2)*(1-ridge)
        hydro=self.hydro_mask(x,y)
        chimneys=hydro*210*smooth(.58,.84,self.noise(x,y,scale=85,channel=2))
        return np.minimum(self.c.max_depth-180,2100+950*macro+210*ridge+80*self.noise(x,y,scale=55,channel=2)+1150*canyon+2650*trench+240*erosion-chimneys)

    def field(self,p):
        x,y,z=p.T; d=-z
        f=np.minimum(np.maximum(self.upper(x,y)-d,d-self.underside(x,y)),self.floor(x,y)-d)
        # faults form open vertical fractures of changing aperture, with depth-restricted members.
        deep=self.fault(x,y); surface=self.fault(x,y,False)
        fm=surface+(deep-surface)*smooth(380,650,d)
        aperture=(fm-.89)*650*(.75+.25*np.sin(d/170+x/450))
        f=np.maximum(f,np.minimum(aperture,1750-d))
        if self.c.cave_density>0:
            for a,b,r in self.caves:
                r=r*self.c.cave_density
                lo=np.minimum(a,b)-r*1.4; hi=np.maximum(a,b)+r*1.4
                sel=np.all((p>=lo)&(p<=hi),axis=1)
                if not np.any(sel):continue
                q=p[sel]; ab=b-a; t=sat((q-a)@ab/np.dot(ab,ab)); dist=np.linalg.norm(q-a-t[:,None]*ab,axis=1)
                broad=self.noise(q[:,0],q[:,1],q[:,2],230,1)
                curvature=self.noise(q[:,0]+30,q[:,1],q[:,2],230,1)+self.noise(q[:,0]-30,q[:,1],q[:,2],230,1)-2*broad
                rock=(.85+.3*broad+curvature)*(.85+.15*self.c.geological_activity)
                rough=12*(self.noise(q[:,0],q[:,1],q[:,2],65,2)-.5)
                f[sel]=np.maximum(f[sel],r*rock-dist+rough)
        return f

    def masks(self,p,normals):
        x,y,z=p.T; d=-z; lower=smooth(1350,1700,d)
        fault=self.fault(x,y); hydro=self.hydro_mask(x,y)*lower
        activity=sat((.12+.65*fault+.45*hydro)*self.c.geological_activity)
        rock=sat(.25+.65*self.noise(x,y,z,650,1)+.1*(1-self.voronoi(x,y)))
        slope=1-np.abs(normals[:,2]); up=sat(normals[:,2])
        e=30.; center=self.floor(x,y)
        curvature=(self.floor(x+e,y)+self.floor(x-e,y)+self.floor(x,y+e)+self.floor(x,y-e)-4*center)/(e*e)
        temp=.18+.45*lower+.35*hydro
        cluster=smooth(.37,.73,self.noise(x,y,z,170,1))
        micro=.3+.7*self.noise(x,y,z,22,2)
        empty=1-smooth(.38,.63,self.noise(x,y,scale=1600))
        vein=np.exp(-(np.sin((z+x*.12+y*.035)/16+3*self.noise(x,y,z,180,1))/.19)**2)
        ner=sat((.07+.93*lower)*activity*(.04+.96*fault)*rock*temp*(.15+.85*hydro)*micro*7*self.c.neralit_density)
        life=sat((.035+.965*lower)*cluster*(.12+.88*empty)*(.45+.55*activity)*self.c.biome_density)
        # A few regional biological/mineral landmarks amplify existing suitable habitat.
        colony=np.exp(-((x-self.hub[0]-700)**2+(y-self.hub[1]+600)**2)/(2*310**2))*lower
        life=sat(life+colony*cluster*.6)
        weights=np.column_stack([(1-lower)*(1-rock)*up*(1-cluster*.8),(1-lower)*rock*(1-cluster*.85),
            (1-lower)*cluster*up*(1-rock)*2,(1-lower)*rock*cluster*1.5,
            lower*rock*cluster*(1-hydro),lower*cluster*(1-rock)*(1-hydro),
            lower*ner*2,lower*hydro*2,lower*(1-cluster)*up,
            lower*slope*1.5,lower*smooth(4200,5400,d)*2])+.000001
        weights/=weights.sum(axis=1,keepdims=True)
        coral=life*(.2+.8*rock)*sat((up+.25)/.9)*(.4+.6*activity)*(weights[:,4]+weights[:,3]+.5*weights[:,7]+.3)
        plant=life*(1-smooth(.35,.78,slope))*up*(1-rock*.6)*(weights[:,2]+weights[:,5]+weights[:,8]+.2)
        out={'depth':d,'fault_density':fault,'geological_activity':activity,'hydrothermal':hydro,
             'temperature':temp,'rock_type':rock,'slope':slope,'curvature':curvature,
             'neralit_density':ner,'life_density':life,'negative_space':1-empty,
             'coral_upper':coral*(1-lower)*self.c.coral_density,
             'coral_lower':coral*lower*self.c.coral_density,
             'plants_upper':plant*(1-lower)*self.c.plant_density,
             'plants_lower':plant*lower*self.c.plant_density,
             'neralit':ner*(.18+.82*vein)*(.2+.8*rock),
             'rocks':(.2+.8*rock)*micro*(.2+.8*empty)*self.c.rock_density,
             'vein':vein,'biome_id':weights.argmax(axis=1).astype(float)}
        for i,name in enumerate(BIOMES):out['biome_'+str(i)]=weights[:,i]
        out['color']=weights@COLORS
        return out

    def mesh(self,ix,iy,step=50):
        # Each cell uses exactly the same lattice phase and tetra decomposition.
        a=np.linspace(-5000+ix*1000,-4000+ix*1000,round(1000/step)+1)
        b=np.linspace(-5000+iy*1000,-4000+iy*1000,round(1000/step)+1)
        c=np.arange(-self.c.max_depth,step*.5,step)
        p=np.stack(np.meshgrid(a,b,c,indexing='ij'),axis=-1); shape=p.shape[:3]
        f=self.field(p.reshape(-1,3)).reshape(shape)
        corners=[(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
        pc=np.stack([p[i:shape[0]-1+i,j:shape[1]-1+j,k:shape[2]-1+k].reshape(-1,3) for i,j,k in corners],axis=1)
        fc=np.stack([f[i:shape[0]-1+i,j:shape[1]-1+j,k:shape[2]-1+k].ravel() for i,j,k in corners],axis=1)
        crossing=(fc.min(axis=1)<0)&(fc.max(axis=1)>=0); pc=pc[crossing];fc=fc[crossing]
        tris=[]
        # polygon winding is corrected using field gradients after welding.
        for tet in [(0,5,1,6),(0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6)]:
            tp=pc[:,tet,:]; tf=fc[:,tet]
            case=((tf<0)*np.array([1,2,4,8])).sum(axis=1)
            for mask in range(1,15):
                sel=case==mask
                if not np.any(sel):continue
                inside=[j for j in range(4) if mask&(1<<j)]; outside=[j for j in range(4) if j not in inside]
                pp=tp[sel]; ff=tf[sel]
                def edge(i,j):
                    t=ff[:,i]/(ff[:,i]-ff[:,j]);return pp[:,i]+t[:,None]*(pp[:,j]-pp[:,i])
                if len(inside)==1:
                    tris.append(np.stack([edge(inside[0],j) for j in outside],axis=1))
                elif len(inside)==3:
                    tris.append(np.stack([edge(outside[0],j) for j in inside],axis=1))
                else:
                    i,j=inside;k,l=outside
                    q=[edge(i,k),edge(i,l),edge(j,l),edge(j,k)]
                    tris.extend([np.stack([q[0],q[1],q[2]],axis=1),np.stack([q[0],q[2],q[3]],axis=1)])
        raw=np.concatenate(tris).reshape(-1,3)
        verts,inv=np.unique(np.round(raw,5),axis=0,return_inverse=True); faces=inv.reshape(-1,3)
        good=(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,0]!=faces[:,2]);faces=faces[good]
        # Gradient: negative is rock; positive is water, hence outward is +gradient.
        normals=np.column_stack([(self.field(verts+np.eye(3)[k]*.5)-self.field(verts-np.eye(3)[k]*.5)) for k in range(3)])
        normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
        cross=np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]])
        flip=np.sum(cross*normals[faces].mean(axis=1),axis=1)<0
        faces[flip]=faces[flip][:,[0,2,1]]
        return verts,faces,normals,self.masks(verts,normals)
