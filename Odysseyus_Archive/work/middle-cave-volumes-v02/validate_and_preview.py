import bpy,sys,json,time,hashlib,bmesh
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import upgrade_volumes as upgrade
graph=upgrade.fields.load_graph();fields=json.loads((ROOT/'volume_fields.json').read_text())
report={'graph_hash':upgrade.verify_graph(),'networks':[]}
def log(*x):print('[QA]',*x,flush=True)
def volume(me):
    me.calc_loop_triangles();v=np.empty((len(me.vertices),3),np.float64);me.vertices.foreach_get('co',v.ravel())
    tri=np.empty((len(me.loop_triangles),3),np.int32);me.loop_triangles.foreach_get('vertices',tri.ravel())
    return float(np.einsum('ij,ij->i',v[tri[:,0]],np.cross(v[tri[:,1]],v[tri[:,2]])).sum()/6)
def components(me):
    edges=np.empty((len(me.edges),2),np.int32);me.edges.foreach_get('vertices',edges.ravel())
    parent=np.arange(len(me.vertices),dtype=np.int32)
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in edges:
        a=root(a);b=root(b)
        if a!=b:parent[a]=b
    roots=np.array([root(i) for i in range(len(parent))]);_,counts=np.unique(roots,return_counts=True)
    return sorted(counts.tolist(),reverse=True)
def ray_inside(bvh,p):
    votes=[]
    for direction in (Vector((1,.173,.317)).normalized(),Vector((-.21,1,.113)).normalized(),Vector((.21,.27,-1)).normalized()):
        origin=p.copy();hits=0
        for step in range(200):
            hit,normal,index,distance=bvh.ray_cast(origin,direction,30000)
            if hit is None:break
            hits+=1;origin=hit+direction*.025
        votes.append(hits%2==1)
    return sum(votes)>=2
upper=bpy.data.objects['MACRO_SEAFLOOR'];entrymods=[m for m in upper.modifiers if m.name.startswith('MIDDLE_ENTRY')]
for m in entrymods:m.show_viewport=False
rocks=[o for o in bpy.data.objects if o.name.startswith('MIDDLE / ROCK ')]
for o in rocks:o.modifiers[0].show_viewport=False
deps=bpy.context.evaluated_depsgraph_get();ev=upper.evaluated_get(deps);me=ev.to_mesh()
v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel());loops=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',loops)
report['upper_coordinates_sha256']=hashlib.sha256(v.tobytes()).hexdigest();report['upper_topology_sha256']=hashlib.sha256(loops.tobytes()).hexdigest()
report['upper_preserved']=report['upper_coordinates_sha256']=='d113d51b74208bec9a9d8831d2e227a9cb7f41c7cf208c02a231ee18d88c7616' and report['upper_topology_sha256']=='b48e002c8f9212da27ea7e322517feeb5d26d61d76b20c7373c2bc56643dca95'
assert report['upper_preserved'],'Upper changed'
grid=v[:,2].reshape(801,801);report['world_rock_reference_m3']=float(np.mean((grid[:-1,:-1]+grid[1:,:-1]+grid[:-1,1:]+grid[1:,1:])/4+1800)*1e8)
ev.to_mesh_clear();log('Original Upper and centreline hashes verified')
for net in graph['networks']:
    start=time.time();obj=bpy.data.objects[f'MIDDLE / VOID {net["id"]:02}'];ev=obj.evaluated_get(deps);me=ev.to_mesh()
    assert len(me.vertices),'Empty cave'
    v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
    polys=[tuple(p.vertices) for p in me.polygons];bvh=BVHTree.FromPolygons(v.tolist(),polys)
    samples=[];bad=[]
    for ei,e in enumerate(net['edges']):
        # Skip the capped endpoint of the surface entrance only.
        for pi,xyz in enumerate(e['points']):
            if pi%3 or e['role']=='ENTRANCE' and pi==0:continue
            p=Vector(xyz);loc,n,idx,d=bvh.find_nearest(p);inside=(p-loc).dot(n)<.01
            if not inside:inside=ray_inside(bvh,p)
            samples.append(float(d))
            if not inside:bad.append({'edge':ei,'sample':pi,'position':xyz,'clearance':d})
    bm=bmesh.new();bm.from_mesh(me);nonmanifold=sum(not e.is_manifold for e in bm.edges);bm.free()
    comp=components(me);euler=len(me.vertices)-len(me.edges)+len(me.polygons)
    item={'id':net['id'],'vertices':len(me.vertices),'faces':len(me.polygons),'nonmanifold_edges':nonmanifold,
          'components':comp,'geometric_handles':len(comp)-euler/2,'graph_cycles':net['cycle_rank'],
          'volume_m3':volume(me),'centreline_samples':len(samples),'outside_samples':bad,
          'minimum_clearance_m':min(samples),'clearance_quantiles_m':np.quantile(samples,[.1,.5,.9]).tolist(),
          'bounds':[v.min(0).tolist(),v.max(0).tolist()],'seconds':time.time()-start}
    report['networks'].append(item)
    ev.to_mesh_clear();(ROOT/'validation.json').write_text(json.dumps(report,indent=2))
    log('Network',net['id'],'faces',item['faces'],'components',comp,'outside',len(bad),'volume km3',item['volume_m3']/1e9)
    assert nonmanifold==0,'Nonmanifold cavity boundary'
    # Keep the full report and preview available even if a geometry check needs correction.
# Exact union volume of the fixed axis-aligned local reference regions.
boxes=np.array([n['region_bounds'] for n in fields['networks']]);axes=[np.unique(boxes[:,:,i]) for i in range(3)];local=0.
for i in range(len(axes[0])-1):
 for j in range(len(axes[1])-1):
  for k in range(len(axes[2])-1):
   lo=np.array([axes[0][i],axes[1][j],axes[2][k]]);hi=np.array([axes[0][i+1],axes[1][j+1],axes[2][k+1]]);q=(lo+hi)/2
   if np.any(np.all(q>boxes[:,0],axis=1)&np.all(q<boxes[:,1],axis=1)):local+=float(np.prod(hi-lo))
total=sum(n['volume_m3'] for n in report['networks']);report['summed_cavity_volume_m3']=total
report['local_reference_union_m3']=local;report['local_void_fraction_estimate']=total/local
report['global_void_fraction_estimate']=total/report['world_rock_reference_m3']
report['fraction_note']='Sum of cavity meshes; local denominator is fixed graph-region union. Entrance tips above Upper and region boundary effects make fractions approximate.'
report['entrances']=[{'network':n['id'],'local_minimum':n['entrance']['topographic_local_minimum'],'rim_rise_m':n['entrance']['rim_median_rise_m']} for n in graph['networks'] if n['entrance']]
import measure_local_volume
report['fixed_corridor_region_measurement']=measure_local_volume.measure(volume)
report['baseline_growth_factor']=total/sum(n['volume_m3'] for n in json.loads((ROOT/'baseline_volumes.json').read_text()))
(ROOT/'validation.json').write_text(json.dumps(report,indent=2));log('Measured fractions',report['local_void_fraction_estimate'],report['global_void_fraction_estimate'])
for m in entrymods:m.show_viewport=True
for o in rocks:o.modifiers[0].show_viewport=True
review=bpy.data.scenes[upgrade.REVIEW];cam=review.camera
cam.location=(10500,-14000,10000);cam.rotation_euler=(Vector((0,0,-750))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=11500
review.render.engine='BLENDER_WORKBENCH';review.render.resolution_x=1600;review.render.resolution_y=1100;review.render.resolution_percentage=100
review.render.image_settings.file_format='PNG';review.render.filepath=str(ROOT/'Cave_Volumes_Overview.png')
review.display.shading.color_type='OBJECT';review.display.shading.light='STUDIO';review.display.shading.show_cavity=True
review.display.shading.cavity_type='BOTH';review.display.shading.background_type='WORLD';review.world.color=(.035,.045,.055)
log('Rendering overview');bpy.ops.render.render(write_still=True,scene=review.name)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend'));log('QA AND OVERVIEW DONE')
if not any(n['outside_samples'] or len(n['components'])!=1 for n in report['networks']):
    import present_volumes
    present_volumes.run()
else:log('DELIVERY HELD: inspect the centreline/component report')
