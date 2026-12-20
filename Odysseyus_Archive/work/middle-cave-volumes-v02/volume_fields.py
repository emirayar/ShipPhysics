"""Volume fields on an immutable, surveyed cave graph. Never calls a graph generator."""
from pathlib import Path
import json,hashlib,math
import numpy as np
ROOT=Path(__file__).resolve().parent
DEFAULTS={'CAVE SCALE':1.25,'TUNNEL MIN RADIUS':10.,'TUNNEL MAX RADIUS':220.,
 'CHAMBER MIN SIZE':35.,'CHAMBER MAX SIZE':850.,'TUNNEL WIDTH VARIATION':.85,
 'CHAMBER SIZE VARIATION':.9,'CAVE ROUGHNESS':1.,'CAVE VOLUME':.20,
 'SOLID ROCK RATIO':.80,'ROCK WEB THICKNESS':24.,'ROOF THICKNESS':40.,'VOXEL SIZE':6.}
LIMITS={'CAVE SCALE':(.5,2.5),'TUNNEL MIN RADIUS':(5,250),'TUNNEL MAX RADIUS':(10,600),
 'CHAMBER MIN SIZE':(10,800),'CHAMBER MAX SIZE':(80,2000),'TUNNEL WIDTH VARIATION':(0,1),
 'CHAMBER SIZE VARIATION':(0,1),'CAVE ROUGHNESS':(0,3),'CAVE VOLUME':(.01,.45),
 'SOLID ROCK RATIO':(.55,.99),'ROCK WEB THICKNESS':(0,100),'ROOF THICKNESS':(20,200),'VOXEL SIZE':(2,12)}

def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def nearest(query,points):
    if not len(points):return np.full(len(query),1e9)
    out=[]
    for start in range(0,len(query),96):
        d=np.asarray(query[start:start+96])[:,None,:]-points[None,:,:]
        out.extend(np.sqrt(np.sum(d*d,axis=2).min(axis=1)))
    return np.array(out)

def load_graph():return json.loads((ROOT/'inputs/frozen_graph.json').read_text())
def hash_graph(g):
    topology=[{'id':n['id'],'nodes':[(q['id'],q['position']) for q in n['nodes']],
       'edges':[(e['a'],e['b'],e['role'],e['points']) for e in n['edges']]} for n in g['networks']]
    return hashlib.sha256(json.dumps(topology,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def make_fields(params=None):
    p=dict(DEFAULTS);p.update(params or {});g=load_graph();seed=int(g['params']['WORLD SEED'])
    for key,(lo,hi) in LIMITS.items():
        if not lo<=p[key]<=hi:raise ValueError(f'{key} must be between {lo} and {hi}')
    if p['TUNNEL MAX RADIUS']<p['TUNNEL MIN RADIUS']:raise ValueError('Max radius must be >= min radius')
    if p['CHAMBER MAX SIZE']<p['CHAMBER MIN SIZE']:raise ValueError('Max chamber size must be >= min chamber size')
    if not .5<=p['CAVE SCALE']<=2.5:raise ValueError('Cave Scale must be 0.5–2.5')
    if not .01<=p['CAVE VOLUME']<=.45:raise ValueError('Cave Volume target must be 1–45%')
    # One independent control, one exact complementary display/edit value.
    p['SOLID ROCK RATIO']=1-p['CAVE VOLUME']
    # Approximate starting gain. Measured SDF volume is reported separately, never inferred from this knob.
    gain=(p['CAVE VOLUME']/.20)**(1/3)*p['CAVE SCALE']
    clouds=[np.array([xyz for e in n['edges'] for xyz in e['points'][::2]]) for n in g['networks']]
    report={'params':p,'frozen_graph_sha256':hash_graph(g),'networks':[]}
    for ni,net in enumerate(g['networks']):
        rng=np.random.default_rng(seed+ni*100003+24671)
        other=np.concatenate([c for i,c in enumerate(clouds) if i!=ni])
        adjacency={n['id']:[] for n in net['nodes']}
        for ei,e in enumerate(net['edges']):adjacency[e['a']].append(ei);adjacency[e['b']].append(ei)
        specs=[];diameters={};clearances={}
        for n in net['nodes']:
            if n['role']!='CHAMBER':continue
            centre=np.array(n['position']);degree=len(adjacency[n['id']]);dead=degree==1
            # A varied population; highly connected nodes become larger hubs.
            if dead:
                raw=rng.uniform(35,65) if rng.random()<.3 else rng.uniform(85,210)
            else:
                bucket=int(rng.choice(4,p=[.12,.23,.35,.30]))
                ranges=[(35,80),(80,200),(200,400),(440,850)]
                raw=rng.uniform(*ranges[bucket])
                if degree>=3:raw=max(raw,rng.uniform(260,500))
            raw=p['CHAMBER MIN SIZE']+(raw-35)/815*(p['CHAMBER MAX SIZE']-p['CHAMBER MIN SIZE'])
            size=(raw*p['CHAMBER SIZE VARIATION']+230*(1-p['CHAMBER SIZE VARIATION']))*gain
            foreign=float(nearest([centre],other)[0]);size=min(size,max(45,(foreign-p['ROCK WEB THICKNESS'])*1.12))
            diameters[n['id']]=float(size);clearances[n['id']]=foreign
            # Central asymmetric body plus overlapping lobes that follow actual incident paths.
            specs.append({'position':centre.tolist(),'axes':[size*.40,size*rng.uniform(.27,.36),size*rng.uniform(.25,.34)],
                          'rotation':[float(rng.uniform(-.25,.25)),float(rng.uniform(-.22,.22)),n['rotation']],
                          'node':n['id'],'role':'CORE','diameter':size})
            chosen=adjacency[n['id']][:min(3,degree)]
            for ei in chosen:
                e=net['edges'][ei];points=np.array(e['points']);points=points if e['a']==n['id'] else points[::-1]
                dist=np.linalg.norm(points-centre,axis=1);ix=min(len(points)-1,max(1,int(np.searchsorted(dist,min(size*.18,100)))))
                direction=points[ix]-centre;direction/=max(np.linalg.norm(direction),1e-8)
                pos=centre+direction*size*.19
                specs.append({'position':pos.tolist(),'axes':[size*.28,size*rng.uniform(.18,.24),size*rng.uniform(.18,.24)],
                   'direction':direction.tolist(),'node':n['id'],'role':'BRANCH LOBE','diameter':size})
        paths=[];kept_radii=[];clipped=0;count=0
        for ei,e in enumerate(net['edges']):
            xyz=np.array(e['points']);dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xyz,axis=0),axis=1))];length=dist[-1]
            if e['role']=='ENTRANCE':
                entrywidth=[12,28,75,20,105,180][ni%6]
                t=dist/max(length,1e-8);start=entrywidth*.5
                target=min(105,max(25,diameters.get(e['b'],160)*.20))
                # A long gradual transition from the mouth to the underground hub.
                radii=start+(target-start)*smooth((t-.10)/.90)
                radii*=1+.10*np.sin(2*np.pi*t+ni)
                paths.append({'edge':ei,'role':e['role'],'points':e['points'],'radii':radii.tolist(),'width':entrywidth})
                continue
            category=int(rng.choice(4,p=[.16,.38,.33,.13]))
            limits=[(10,25),(25,60),(60,120),(120,220)][category]
            stops=max(4,min(8,int(length/140)+3));ts=np.linspace(0,1,stops)
            raw=rng.uniform(*limits,stops)
            # A broad passage can pinch and then expand again; avoid periodic bead patterns.
            if category>=2:raw[int(rng.integers(1,stops-1))]=rng.uniform(18,40)
            raw=limits[0]+(raw-limits[0])*p['TUNNEL WIDTH VARIATION']+(1-p['TUNNEL WIDTH VARIATION'])*(limits[1]-limits[0])*.5
            raw=p['TUNNEL MIN RADIUS']+(raw-10)/210*(p['TUNNEL MAX RADIUS']-p['TUNNEL MIN RADIUS'])
            raw*=gain
            t=dist/max(length,1e-8);idx=np.minimum((t*(stops-1)).astype(int),stops-2);u=smooth(t*(stops-1)-idx)
            radii=raw[idx]*(1-u)+raw[idx+1]*u
            # Leave rock between unrelated nearby routes; node junctions may blend together.
            unrelated=[np.array(q['points'][::2]) for qi,q in enumerate(net['edges']) if qi!=ei and not {e['a'],e['b']}&{q['a'],q['b']}]
            local=nearest(xyz,np.concatenate(unrelated)) if unrelated else np.full(len(xyz),1e9)
            cap=np.minimum((local-p['ROCK WEB THICKNESS'])*.47,(nearest(xyz,other)-p['ROCK WEB THICKNESS'])*.43)
            cap=np.maximum(p['TUNNEL MIN RADIUS'],cap)
            radii=np.minimum(radii,cap)
            # Match the approaches to chamber openings without abrupt flared end caps.
            for endpoint,blend in ((e['a'],1-smooth(dist/110)),(e['b'],1-smooth((length-dist)/110))):
                hub=min(140,diameters.get(endpoint,100)*.24)
                radii=radii*(1-blend)+np.minimum(hub,cap)*blend
            # Bound slope to obtain traversable, gradual expansions.
            for _ in range(2):
                for i in range(1,len(radii)):radii[i]=min(radii[i],radii[i-1]+.42*(dist[i]-dist[i-1]))
                for i in range(len(radii)-2,-1,-1):radii[i]=min(radii[i],radii[i+1]+.42*(dist[i+1]-dist[i]))
            clipped+=int(np.sum(cap<np.max(raw)));count+=len(radii);kept_radii.extend(radii)
            paths.append({'edge':ei,'role':e['role'],'points':e['points'],'radii':radii.tolist(),'requested_class':category})
        # Fixed construction regions, independent of chosen scale, for meaningful local occupancy.
        cloud=clouds[ni];lo=cloud.min(0)-[350,350,300];hi=cloud.max(0)+[350,350,100]
        lo[:2]=np.maximum(lo[:2],-4950);hi[:2]=np.minimum(hi[:2],4950)
        lo[2]=max(lo[2],-1760);hi[2]=-350
        report['networks'].append({'id':net['id'],'paths':paths,'chambers':specs,'diameters':diameters,
            'region_bounds':[lo.tolist(),hi.tolist()],'radius_range':[float(min(kept_radii)),float(max(kept_radii))],
            'radius_quantiles':np.quantile(kept_radii,[.1,.5,.9]).tolist(),'clearance_limited_samples':clipped,'samples':count})
    return report

if __name__=='__main__':
    data=make_fields();(ROOT/'volume_fields.json').write_text(json.dumps(data,indent=2))
    print(json.dumps({'graph_hash':data['frozen_graph_sha256'],'networks':[{k:n[k] for k in ('id','radius_range','radius_quantiles','region_bounds')} for n in data['networks']]},indent=2))
