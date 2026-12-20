import bpy,json,time,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
g=json.loads((ROOT/'network_graph.json').read_text())
report={'networks':[]}
def log(*x):print('[VALIDATE]',*x,flush=True)
upper=bpy.data.objects['MACRO_SEAFLOOR']
for m in upper.modifiers:
    if m.name.startswith('MIDDLE_ENTRY'):m.show_viewport=False
for o in bpy.data.objects:
    if o.name.startswith('MIDDLE / ROCK '):
        for m in o.modifiers:m.show_viewport=False
deps=bpy.context.evaluated_depsgraph_get()
ev=upper.evaluated_get(deps);me=ev.to_mesh()
v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
loops=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',loops)
meta=json.loads((ROOT/'inputs/upper_state.json').read_text())
report['untouched_upper_coordinates']=hashlib.sha256(v.tobytes()).hexdigest()==meta['coords_sha256']
report['untouched_upper_topology']=hashlib.sha256(loops.tobytes()).hexdigest()==meta['loops_sha256'];ev.to_mesh_clear()
assert report['untouched_upper_coordinates'] and report['untouched_upper_topology']
log('Upper exact preservation verified')
for net in g['networks']:
    t=time.time();obj=bpy.data.objects[f'MIDDLE / VOID {net["id"]:02}'];ev=obj.evaluated_get(deps);me=ev.to_mesh()
    log('Evaluated',net['id'],len(me.vertices),len(me.polygons))
    if not len(me.vertices):raise RuntimeError('Empty cavity output')
    v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
    edges=np.empty((len(me.edges),2),np.int32);me.edges.foreach_get('vertices',edges.ravel())
    parent=np.arange(len(v),dtype=np.int32)
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in edges:
        a=root(a);b=root(b)
        if a!=b:parent[a]=b
    roots=np.array([root(i) for i in range(len(v))]);ids,counts=np.unique(roots,return_counts=True)
    polys=[tuple(p.vertices) for p in me.polygons];bvh=BVHTree.FromPolygons(v.tolist(),polys,all_triangles=False)
    checks=[]
    for e in net['edges']:
        for xyz in e['points'][::4]:
            p=Vector(xyz);loc,normal,idx,dist=bvh.find_nearest(p)
            checks.append({'inside':(p-loc).dot(normal)<.01,'clearance':dist,'edge':[e['a'],e['b']],'position':xyz})
    bad=[x for x in checks if not x['inside'] or x['clearance']<.75]
    item={'id':net['id'],'vertices':len(v),'faces':len(me.polygons),'surface_components':len(ids),'component_sizes':sorted(counts.tolist(),reverse=True),
          'centreline_samples':len(checks),'centreline_failures':bad[:30],'min_clearance_m':min(x['clearance'] for x in checks),
          'bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()],'seconds':time.time()-t}
    report['networks'].append(item)
    # Reusable QA cache only; the scene still retains the procedural Geometry Nodes.
    np.savez_compressed(ROOT/f'inputs/cavity_{net["id"]:02}.npz',vertices=v,edges=edges)
    ev.to_mesh_clear();(ROOT/'geometry_validation.json').write_text(json.dumps(report,indent=2))
    log('Network result',net['id'],'components',len(ids),'bad samples',len(bad),'min clearance',item['min_clearance_m'])
log('DONE')
