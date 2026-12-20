import bpy,sys,json,collections
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from fields import World,Config,BIOMES
from controls import export_cell,export_prototypes,register

report={'blender':bpy.app.version_string,'scenes':{},'seams':{},'errors':[]};register()
for scene in bpy.data.scenes:
    bpy.context.window.scene=scene;counts=collections.Counter();near=collections.Counter()
    for inst in bpy.context.evaluated_depsgraph_get().object_instances:
        if inst.is_instance:
            cat=inst.object.original.name.split('_')[0];counts[cat]+=1
            if scene.camera and (inst.matrix_world.translation-scene.camera.location).length<40:near[cat]+=1
    report['scenes'][scene.name]={'instances':dict(counts),'within_40m_of_camera':dict(near)}
    for o in scene.objects:
        for m in o.modifiers:
            if m.type=='NODES' and len(m.node_warnings):report['errors'].append(o.name+str(list(m.node_warnings)))
scene=bpy.data.scenes['00 / WORLD 10km / geological structure'];bpy.context.window.scene=scene
w=World(Config(**json.loads(scene['neralit_config'])));cells=[c for c in bpy.data.collections if c.name.startswith('CELL_')];report['cells']=len(cells)
bound={};biomes=np.zeros(11);points=[];density={'Upper':[],'Lower':[]}
for c in cells:
    verts=[]
    for o in c.objects:
        a=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);verts.append(a);points.append(a)
        v=np.empty(len(a));o.data.attributes['biome_id'].data.foreach_get('value',v);biomes+=np.bincount(v.astype(int),minlength=11)
        if o['Layer'] in density:
            o.data.attributes['life_density'].data.foreach_get('value',v);density[o['Layer']].extend(v.tolist())
    bound[c.name]=np.unique(np.round(np.concatenate(verts),4),axis=0)
mismatch=[];checked=0
for x in range(10):
    for y in range(10):
        for axis,nx,ny in [(0,x+1,y),(1,x,y+1)]:
            if nx>9 or ny>9:continue
            a=bound[f'CELL_{x:02}_{y:02}'];b=bound[f'CELL_{nx:02}_{ny:02}'];value=-4000+(x if axis==0 else y)*1000
            aa=set(map(tuple,a[a[:,axis]==value]));bb=set(map(tuple,b[b[:,axis]==value]));checked+=1
            if aa!=bb:mismatch.append([x,y,axis,len(aa-bb),len(bb-aa)])
points=np.concatenate(points);report['bounds_m']=[points.min(axis=0).tolist(),points.max(axis=0).tolist()]
report['seams']={'checked_pairs':checked,'mismatches':mismatch};report['biome_vertex_counts']=dict(zip(BIOMES,biomes.astype(int).tolist()))
report['life_mask_mean']={k:float(np.mean(v)) for k,v in density.items()}
a,f,_,_=w.mesh(4,5,50);b,ff,_,_=World(w.c).mesh(4,5,50);report['repeat_seed_equal']=bool(np.array_equal(a,b) and np.array_equal(f,ff))
new=World(Config(seed=w.c.seed+1));p=np.random.default_rng(77).uniform(-4800,4800,(1000,2));report['changed_seed_floor_difference_m']=float(np.abs(w.floor(*p.T)-new.floor(*p.T)).mean())
report['fault_paths']=len(w.faults);report['cave_segments']=len(w.caves);report['hydro_centers']=len(w.hydro)
(ROOT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('V02_VALIDATION',json.dumps(report),flush=True)
assert report['cells']==100 and checked==180 and not mismatch
assert report['bounds_m'][0][2]<-5000 and report['repeat_seed_equal'] and not report['errors']
assert np.all(biomes>0)
assert report['scenes']['02 / LOWER living mineral garden']['within_40m_of_camera'].get('BSH',0)>25
assert report['scenes']['02 / LOWER living mineral garden']['within_40m_of_camera'].get('LGL',0)>25
if '--export' in sys.argv:
    exports=[]
    for lod in range(4):
        r=export_cell(4,5,lod);exports.append(r);print('EXPORTED',r,flush=True)
    (ROOT/'export_validation.json').write_text(json.dumps(exports,indent=2),encoding='utf8')
if '--prototypes' in sys.argv:print('PROTOTYPES',export_prototypes(),flush=True)
print('V02_CHECKS_PASS',flush=True)
