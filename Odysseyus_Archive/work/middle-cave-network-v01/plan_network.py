"""Seeded cave graphs guided by the evaluated (unchanged) Upper surface.

Coordinates are metres; +Z up, sea level 0. No terrain synthesis here.
"""
from pathlib import Path
import json, math
import numpy as np

ROOT = Path(__file__).resolve().parent
DEFAULTS = {
    'WORLD SEED':849231, 'CAVE NETWORK DENSITY':1.0,
    'CAVE ENTRANCE COUNT':6, 'ENTRANCE SIZE':1.0, 'CAVE NODE COUNT':22,
    'CHAMBER SIZE':1.0, 'TUNNEL LENGTH':1.0, 'TUNNEL WIDTH':1.0,
    'BRANCH PROBABILITY':0.48, 'DEAD END PROBABILITY':0.30,
    'LOOP PROBABILITY':0.28, 'VERTICAL SHAFT PROBABILITY':0.19,
    'LOWER EXIT PROBABILITY':0.25, 'CAVE DEPTH':1.0,
    'CAVE ROUGHNESS':1.0, 'GEOLOGICAL INFLUENCE':0.8, 'FAULT INFLUENCE':0.65,
}

class Survey:
    def __init__(self, path=None):
        self.data=np.load(path or ROOT/'inputs/upper_survey.npz')
        self.v=self.data['vertices']; self.n=int(round(len(self.v)**0.5))
        assert self.n*self.n==len(self.v)
        self.step=10000/(self.n-1)
        self.z=self.v[:,2].reshape(self.n,self.n)
        self.fields={k:self.data[k].reshape(self.n,self.n) for k in ('geological_activity','fault_density','canyon_depth','rock_exposure')}
    def indices(self, xy):
        return np.clip(np.rint((np.asarray(xy)+5000)/self.step).astype(int),0,self.n-1)
    def sample(self, xy, field='z'):
        ij=self.indices(xy); a=self.z if field=='z' else self.fields[field]
        return a[ij[...,0],ij[...,1]]
    def direction(self, xy):
        # Least rising direction of the local topography, with canyon-scale curvature.
        offsets=np.array([[1,0],[-1,0],[0,1],[0,-1]])*125
        z=self.sample(np.asarray(xy)+offsets)
        gradient=np.array([z[0]-z[1],z[2]-z[3]])
        return math.atan2(gradient[0],-gradient[1])
    def minima(self, count, rng):
        z=self.z
        mask=np.ones(z.shape,bool)
        for dx,dy in ((4,0),(-4,0),(0,4),(0,-4),(3,3),(-3,3),(3,-3),(-3,-3)):
            mask &= z<=np.roll(z,(dx,dy),(0,1))+0.04
        mask[:55]=False;mask[-55:]=False;mask[:,:55]=False;mask[:,-55:]=False
        mask &= z<-285
        ij=np.argwhere(mask); xy=ij*self.step-5000; zz=z[ij[:,0],ij[:,1]]
        angles=np.linspace(0,math.tau,32,endpoint=False)
        ring=xy[:,None,:]+np.stack([np.cos(angles),np.sin(angles)],axis=-1)[None,:,:]*210
        rise=self.sample(ring)-zz[:,None]
        good=(np.median(rise,axis=1)>12)&(np.mean(rise>5,axis=1)>.60)
        ij,xy,zz,rise=ij[good],xy[good],zz[good],rise[good]
        score=-zz+np.median(rise,axis=1)*.45+rng.uniform(0,15,len(zz))
        found=[]
        for idx in np.argsort(score)[::-1]:
            if all(np.linalg.norm(xy[idx]-np.array(p['position'][:2]))>1600 for p in found):
                found.append({'position':[float(xy[idx,0]),float(xy[idx,1]),float(zz[idx])],
                              'rim_median_rise_m':float(np.median(rise[idx])),
                              'rim_higher_fraction':float(np.mean(rise[idx]>5)),
                              'grid_index':[int(x) for x in ij[idx]],
                              'topographic_local_minimum':True})
                if len(found)>=count: break
        if len(found)<count: raise ValueError(f'Only {len(found)} separated qualified minima for {count} entrances; lower count or inspect survey.')
        return found

def curve_path(a,b,width,rng,roughness):
    a,b=np.array(a,float),np.array(b,float); delta=b-a; length=np.linalg.norm(delta)
    tangent=delta/max(length,1e-9)
    side=np.cross(tangent,[0,0,1])
    if np.linalg.norm(side)<1e-6:side=np.array([1.,0.,0.])
    side/=max(np.linalg.norm(side),1e-9)
    up=np.cross(side,tangent)
    t=np.linspace(0,1,max(8,int(length/14)+1))
    bend=min(length*.22,85)*rng.uniform(-1,1)
    p=a+t[:,None]*delta+np.sin(np.pi*t)[:,None]*side*bend
    p+=np.sin(2*np.pi*t)[:,None]*up*min(length*.08,34)*rng.uniform(.3,1)
    p+=np.sin(3*np.pi*t)[:,None]*side*min(length*.04,16)*rng.uniform(-1,1)
    phase=rng.uniform(0,6.28)
    radius=width*.5*(1+.24*np.sin(t*math.tau*2+phase)+.10*np.sin(t*math.tau*5+phase*.7))
    return p.tolist(),radius.tolist()

def generate(params=None, survey=None):
    p=dict(DEFAULTS);p.update(params or {});s=survey or Survey()
    for key in ('BRANCH PROBABILITY','DEAD END PROBABILITY','LOOP PROBABILITY','VERTICAL SHAFT PROBABILITY','LOWER EXIT PROBABILITY','GEOLOGICAL INFLUENCE','FAULT INFLUENCE'):
        if not 0<=p[key]<=1:raise ValueError(key+' must be between 0 and 1')
    for key in ('CAVE NETWORK DENSITY','ENTRANCE SIZE','CHAMBER SIZE','TUNNEL LENGTH','TUNNEL WIDTH','CAVE DEPTH'):
        if not .25<=p[key]<=3:raise ValueError(key+' must be between 0.25 and 3')
    if not 0<=int(p['CAVE ENTRANCE COUNT'])<=12:raise ValueError('Entrance count must be between 0 and 12')
    if not 6<=int(p['CAVE NODE COUNT'])<=80:raise ValueError('Node count must be between 6 and 80')
    rng=np.random.default_rng(int(p['WORLD SEED']))
    count=int(p['CAVE ENTRANCE COUNT']); entrances=s.minima(count,rng) if count else []
    nnet=max(count,round(8*p['CAVE NETWORK DENSITY']))
    centres=[np.array(x['position'][:2]) for x in entrances]
    # Closed networks still prefer the existing canyon/deformation signal.
    for j in range(nnet-count):
        candidates=rng.uniform(-3900,3900,(1400,2))
        distance=np.min(np.linalg.norm(candidates[:,None,:]-np.array(centres)[None,:,:],axis=2),axis=1) if centres else np.full(1400,2000)
        geology=s.sample(candidates,'geological_activity')
        score=distance+geology*350*p['GEOLOGICAL INFLUENCE']
        centres.append(candidates[np.argmax(score)])
    widths=[12,32,76,24,118,172]
    networks=[]
    for ni,centre in enumerate(centres):
        local=np.random.default_rng(int(p['WORLD SEED'])+104729*(ni+1))
        rootdepth=max(430,(455+ni*38 if ni<count else 740+(ni-count)*280)*p['CAVE DEPTH'])
        orientation=s.direction(centre)+local.uniform(-.55,.55)
        nodes=[];edges=[];degree=[];blocked=set()
        def addnode(pos,size,role='CHAMBER'):
            idx=len(nodes); nodes.append({'id':idx,'position':list(map(float,pos)), 'diameter':float(size),
                'axes':[float(size*.5),float(size*local.uniform(.25,.43)),float(size*local.uniform(.20,.42))],
                'rotation':float(orientation+local.uniform(-.6,.6)), 'role':role,
                'shape_seed':int(local.integers(1,1000000))});degree.append(0);return idx
        def addedge(a,b,role='TUNNEL',width=None):
            w=float(width or local.uniform(12,44)*p['TUNNEL WIDTH'])
            points,radii=curve_path(nodes[a]['position'],nodes[b]['position'],w,local,p['CAVE ROUGHNESS'])
            if role=='ENTRANCE':
                # Cross the surveyed low point before the deeper passage bends.
                # Otherwise a narrow shaft can lean below an intact surface lid.
                xyz=np.asarray(points);start=np.array(nodes[a]['position']);end=np.array(nodes[b]['position'])
                t=np.linspace(0,1,len(xyz));straight=start+t[:,None]*(end-start)
                u=np.clip((start[2]-xyz[:,2]-38)/75,0,1);blend=u*u*(3-2*u)
                xyz[:,:2]=straight[:,:2]+(xyz[:,:2]-straight[:,:2])*blend[:,None]
                points=xyz.tolist()
                if w>50:
                    # Broad fault mouths lead to narrower shafts instead of punched round wells.
                    depth=start[2]-xyz[:,2];blend=np.clip((depth-65)/80,0,1)
                    radii=(np.asarray(radii)*(.58+.42*blend)).tolist()
            edges.append({'a':a,'b':b,'role':role,'width':w,'points':points,'radii':radii})
            degree[a]+=1;degree[b]+=1
        addnode([*centre,-rootdepth],local.uniform(70,140)*p['CHAMBER SIZE'])
        total=max(6,int(p['CAVE NODE COUNT']*local.uniform(.72,1.28)))
        for i in range(1,total):
            if local.random()<p['BRANCH PROBABILITY']:
                pool=[k for k in range(len(nodes)) if degree[k]<3 and k not in blocked]
                parent=int(local.choice(pool or list(range(len(nodes)))))
            else: parent=i-1 if i-1 not in blocked else int(local.choice([k for k in range(len(nodes)) if k not in blocked] or [0]))
            a=np.array(nodes[parent]['position'])
            shaft=local.random()<p['VERTICAL SHAFT PROBABILITY']
            best=None;bestscore=-1e9
            for _ in range(32):
                angle=orientation+local.choice([0,math.pi])+local.normal(0,.72+1-p['FAULT INFLUENCE'])
                length=local.uniform(155,440)*p['TUNNEL LENGTH']
                horizontal=length*(.27 if shaft else 1)
                xy=a[:2]+horizontal*np.array([math.cos(angle),math.sin(angle)])
                if np.linalg.norm(xy-centre)>1000 or np.max(np.abs(xy))>4600:continue
                dz=local.uniform(150,300) if shaft else local.uniform(-55,140)
                depth=np.clip(-a[2]+dz*p['CAVE DEPTH'],395,max(650,(1340+ni*17)*p['CAVE DEPTH']))
                pos=np.array([*xy,-depth]);dist=np.min(np.linalg.norm(np.array([n['position'] for n in nodes])-pos,axis=1))
                # Coupled to the real Upper geology; no fabricated fault density when zero.
                geo=float(s.sample(xy,'geological_activity'))
                fault=float(s.sample(xy,'fault_density'))
                score=dist+geo*100*p['GEOLOGICAL INFLUENCE']+fault*160*p['FAULT INFLUENCE']
                if score>bestscore:best,bestscore=pos,score
            if best is None:best=a+np.array([local.uniform(-90,90),local.uniform(-90,90),-150])
            size=local.choice([local.uniform(16,30),local.uniform(35,95),local.uniform(110,245)],p=[.22,.53,.25])
            if i==total-3 and ni in (1,4,7):size=local.uniform(330,470)
            addnode(best,size*p['CHAMBER SIZE']);addedge(parent,i,'SHAFT' if shaft else 'TUNNEL')
            if i>3 and local.random()<p['DEAD END PROBABILITY']:blocked.add(i)
        # Add graph cycles without consuming protected dead ends.
        existing={tuple(sorted((e['a'],e['b']))) for e in edges}
        candidates=[]
        for a in range(total):
            for b in range(a+1,total):
                d=np.linalg.norm(np.array(nodes[a]['position'])-nodes[b]['position'])
                if 130<d<700 and (a,b) not in existing and a not in blocked and b not in blocked:
                    candidates.append((d,a,b))
        local.shuffle(candidates)
        for d,a,b in candidates:
            if degree[a]<4 and degree[b]<4 and local.random()<p['LOOP PROBABILITY']*.30:
                addedge(a,b,'LOOP');existing.add((a,b))
        entry=None
        if ni<count:
            entry=dict(entrances[ni]);entry['width']=widths[ni%len(widths)]*p['ENTRANCE SIZE']
            entry['kind']=['NARROW FRACTURE','INCLINED FISSURE','CANYON COLLAPSE','BROKEN SHAFT','ROCK ARCH','MAJOR FRACTURE'][ni%6]
            ep=np.array(entry['position']);eid=addnode(ep+[0,0,18],entry['width'],'UPPER_MOUTH')
            # Distinct macroscopic mouths aligned with the inferred geological strike.
            mouth_axes=[(.75,.25,2.5),(.85,.24,1.1),(.95,.30,.70),(.62,.34,1.65),(.63,.20,.55),(.92,.23,.55)][ni%6]
            nodes[eid]['axes']=[float(entry['width']*x) for x in mouth_axes]
            nodes[eid]['rotation']=float(orientation)
            # The mouth crosses the surface and then bends toward the entry chamber.
            addedge(eid,0,'ENTRANCE',entry['width']);entry['node']=eid
        lower=None
        if ni>=1 and local.random()<p['LOWER EXIT PROBABILITY']:
            deep=max(range(total),key=lambda i:-nodes[i]['position'][2])
            nodes[deep]['diameter']=max(340,nodes[deep]['diameter']);nodes[deep]['axes']=[190,125,100]
            a=np.array(nodes[deep]['position']);a[2]=min(a[2],-1280*p['CAVE DEPTH']);nodes[deep]['position']=a.tolist()
            # Recalculate attached paths when the selected deep cavern is lowered.
            for e in edges:
                if deep in (e['a'],e['b']):e['points'],e['radii']=curve_path(nodes[e['a']]['position'],nodes[e['b']]['position'],e['width'],local,p['CAVE ROUGHNESS'])
            end=a+np.array([local.uniform(75,180),local.uniform(-130,130),-340])
            end[2]=min(end[2],-1900*p['CAVE DEPTH'])
            ei=addnode(end,92,'FUTURE_LOWER');addedge(deep,ei,'LOWER_SHAFT',local.uniform(65,95))
            lower={'from':deep,'node':ei,'position':end.tolist(),'future_only':True}
        for i,n in enumerate(nodes):n['degree']=degree[i];n['dead_end']=degree[i]==1 and n['role']=='CHAMBER'
        networks.append({'id':ni,'centre':centre.tolist(),'nodes':nodes,'edges':edges,'entrance':entry,'lower_exit':lower,
                         'cycle_rank':len(edges)-len(nodes)+1,'closed':entry is None and lower is None})
    return {'version':1,'params':p,'survey':'inputs/upper_survey.npz','networks':networks,
            'coordinate_system':'meters, Z up, sea level Z=0',
            'fault_source_note':'Actual Upper fault_density is sampled; zero remains zero. Terrain-aligned fracture direction is inferred separately.'}

def stats(g):
    nets=g['networks']; nodes=[n for x in nets for n in x['nodes']];edges=[e for x in nets for e in x['edges']]
    return {'networks':len(nets),'nodes':len(nodes),'edges':len(edges),'cycles':sum(x['cycle_rank'] for x in nets),
      'dead_ends':sum(n['dead_end'] for n in nodes),'entrances':sum(x['entrance'] is not None for x in nets),
      'future_lower_exits':sum(x['lower_exit'] is not None for x in nets), 'closed_networks':sum(x['closed'] for x in nets),
      'tunnel_km':sum(float(np.linalg.norm(np.diff(e['points'],axis=0),axis=1).sum()) for e in edges)/1000,
      'depth_range_m':[-max(n['position'][2] for n in nodes),-min(n['position'][2] for n in nodes)]}

if __name__=='__main__':
    g=generate();(ROOT/'network_graph.json').write_text(json.dumps(g,indent=2));print(json.dumps(stats(g),indent=2))
