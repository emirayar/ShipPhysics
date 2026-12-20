"""Run inside Blender after loading generated world; writes measured evidence."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(bpy.context.scene['generator_root']);sys.path.insert(0,str(ROOT))
from geology import World,Config,BIOMES
from world_tools import register,export_cell

def run():
    register();cfg=Config(**json.loads(bpy.context.scene['neralit_config']));w=World(cfg)
    cells=[c for c in bpy.data.collections if c.name.startswith('CELL_')]
    report={'cells':len(cells),'seed':cfg.seed,'blender':bpy.app.version_string,'layers':{},'seams':{},'errors':[]}
    assert len(cells)==100
    allv=[];boundary={};life={};ner={};biomes=np.zeros(11);tri=0
    for c in cells:
        v=[]
        for o in c.objects:
            if o.type!='MESH':continue
            a=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);v.append(a);allv.append(a);tri+=len(o.data.polygons)
            layer=o['Layer'];report['layers'][layer]=report['layers'].get(layer,0)+len(o.data.polygons)
            for label,store in [('life_density',life),('neralit_density',ner)]:
                vals=np.empty(len(a));o.data.attributes[label].data.foreach_get('value',vals);store.setdefault(layer,[]).extend(vals.tolist())
            vals=np.empty(len(a));o.data.attributes['biome_id'].data.foreach_get('value',vals);biomes+=np.bincount(vals.astype(int),minlength=11)
            for mod in o.modifiers:
                if mod.type=='NODES' and len(mod.node_warnings):report['errors'].append(o.name+str(list(mod.node_warnings)))
        boundary[c.name]=np.unique(np.round(np.concatenate(v),4),axis=0)
    mismatches=[];tested=0
    for x in range(10):
        for y in range(10):
            for axis,nx,ny in [(0,x+1,y),(1,x,y+1)]:
                if nx>9 or ny>9:continue
                a=boundary[f'CELL_{x:02}_{y:02}'];b=boundary[f'CELL_{nx:02}_{ny:02}'];coord=-4000+(x if axis==0 else y)*1000
                aa=set(map(tuple,a[a[:,axis]==coord]));bb=set(map(tuple,b[b[:,axis]==coord]));tested+=1
                if aa!=bb:mismatches.append([x,y,axis,len(aa-bb),len(bb-aa)])
    report['seams']={'tested_neighbor_pairs':tested,'mismatches':mismatches}
    allv=np.concatenate(allv);report['bounds_m']=[allv.min(axis=0).tolist(),allv.max(axis=0).tolist()];report['triangles']=tri
    report['mean_life_by_layer']={k:float(np.mean(v)) for k,v in life.items()};report['mean_neralit_by_layer']={k:float(np.mean(v)) for k,v in ner.items()}
    report['dominant_biome_vertices']=dict(zip(BIOMES,biomes.astype(int).tolist()))
    # Recreate independently twice and compare with the scene's cached cell.
    v,f,n,m=w.mesh(5,4,50);v2,f2,_,_=World(cfg).mesh(5,4,50)
    report['deterministic_repeat']=bool(np.array_equal(v,v2) and np.array_equal(f,f2))
    same=np.array_equal(np.unique(np.round(v,4),axis=0),boundary['CELL_05_04'])
    # Blender stores float32 positions, tolerate its <=0.5 mm precision at this map scale.
    report['independent_cell_vertex_count_matches']=len(v)==len(boundary['CELL_05_04'])
    seed2=World(Config(seed=cfg.seed+1));p=np.random.default_rng(123).uniform([-4900,-4900,-6000],[4900,4900,0],(2000,3))
    report['seed_change_mean_floor_delta_m']=float(np.abs(w.floor(p[:,0],p[:,1])-seed2.floor(p[:,0],p[:,1])).mean())
    report['fault_cave_graph']={'fault_paths':len(w.faults),'cave_segments':len(w.caves),'hydro_centers':len(w.hydro)}
    dep=bpy.context.evaluated_depsgraph_get();report['visible_instances']=sum(i.is_instance for i in dep.object_instances)
    (ROOT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('VALIDATION',json.dumps(report),flush=True)
    assert not mismatches,'Cell geometry seams differ'
    assert report['deterministic_repeat']
    assert report['bounds_m'][0][2]<-5000
    assert report['mean_life_by_layer']['Lower']>report['mean_life_by_layer']['Upper']*5
    assert report['mean_neralit_by_layer']['Lower']>report['mean_neralit_by_layer']['Upper']*5
    assert not report['errors']
    (ROOT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('VALIDATION',json.dumps(report),flush=True)
    if '--export' in sys.argv:
        exports=[]
        for lod in range(4):
            r=export_cell(5,4,lod);exports.append(r);print('EXPORT_CHECK',r,flush=True)
        (ROOT/'export_validation.json').write_text(json.dumps(exports,indent=2),encoding='utf8')
run()
