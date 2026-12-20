import numpy as np
from dataclasses import dataclass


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
