import bpy,json,time,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
g=json.loads((ROOT/'network_graph.json').read_text());report={'entries':[],'rocks':[]}
def log(*x):print('[ROCK QA]',*x,flush=True)
deps=bpy.context.evaluated_depsgraph_get()
upper=bpy.data.objects['MACRO_SEAFLOOR'];ev=upper.evaluated_get(deps);me=ev.to_mesh()
v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
bvh=BVHTree.FromPolygons(v.tolist(),[p.vertices[:] for p in me.polygons],all_triangles=False)
report['upper_with_entries']={'vertices':len(v),'faces':len(me.polygons),'zmin':float(v[:,2].min()),'zmax':float(v[:,2].max())}
log('Upper opened',report['upper_with_entries'])
baseline=np.load(ROOT/'inputs/upper_survey.npz')['vertices']
oldmap={tuple(q[:2]):float(q[2]) for q in baseline}
same=[];new=[]
for q in v:
 k=tuple(q[:2])
 if k in oldmap:same.append(abs(float(q[2])-oldmap[k]))
 else:new.append(q)
report['preserved_original_vertices']=len(same);report['max_existing_vertex_displacement_m']=max(same)
report['new_boundary_vertices']=len(new)
assert max(same)<.001,'Upper existing heights changed'
assert v[:,2].min()>=baseline[:,2].min()-.01,'Surface boolean introduced underground walls/caps'
for net in g['networks']:
 if not net['entrance']:continue
 entry=net['entrance'];q=Vector(entry['position']);origin=q+Vector((0,0,2))
 hit,normal,idx,distance=bvh.ray_cast(origin,Vector((0,0,-1)),600)
 item={'network':net['id'],'upper_surface_open':hit is None or hit.z<q.z-4,'surface_hit':list(hit) if hit else None,'ground_depth':-q.z}
 report['entries'].append(item);log('Entry',item)
ev.to_mesh_clear()
for obj in bpy.data.objects:
 if not obj.name.startswith('MIDDLE / ROCK '):continue
 ev=obj.evaluated_get(deps);me=ev.to_mesh()
 coords=[v.co[:] for v in me.vertices];polys=[p.vertices[:] for p in me.polygons]
 rockbvh=BVHTree.FromPolygons(coords,polys,all_triangles=False)
 checks=[]
 ix,iy=int(obj.name[-2]),int(obj.name[-1]);lo=np.array([-5000+2000*ix,-5000+2000*iy]);hi=lo+2000
 for net in g['networks']:
  for n in net['nodes']:
   q=np.array(n['position'])
   if n['role']=='CHAMBER' and np.all(q[:2]>lo+5) and np.all(q[:2]<hi-5):
    loc,norm,idx,dist=rockbvh.find_nearest(Vector(q));outside=(Vector(q)-loc).dot(norm)>-.01
    checks.append({'network':net['id'],'node':n['id'],'void_in_solid':outside,'clearance':dist})
 item={'module':obj.name,'vertices':len(me.vertices),'faces':len(me.polygons),'chambers_checked':len(checks),'failures':[x for x in checks if not x['void_in_solid']]}
 report['rocks'].append(item);ev.to_mesh_clear();log('Module',obj.name,'chambers',len(checks),'failures',len(item['failures']))
 (ROOT/'rock_entry_validation.json').write_text(json.dumps(report,indent=2))
assert all(x['upper_surface_open'] for x in report['entries'])
assert all(not x['failures'] for x in report['rocks'])
report['passed']=True;(ROOT/'rock_entry_validation.json').write_text(json.dumps(report,indent=2));log('PASS')
