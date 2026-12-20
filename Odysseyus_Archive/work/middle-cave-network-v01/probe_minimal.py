import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_middle as b,plan_network as p
bpy.ops.wm.read_factory_settings(use_empty=True)
g=p.generate();net=g['networks'][0];coll=b.collection('probe');mat=b.material()
cu=b.curves_obj(net,coll);pts=b.mesh_obj('points',[n['position'] for n in net['nodes']],[],coll)
b.attr(pts.data,'chamber_axes','FLOAT_VECTOR',[n['axes'] for n in net['nodes']]);b.attr(pts.data,'chamber_rotation','FLOAT_VECTOR',[(0,0,n['rotation']) for n in net['nodes']])
pts.modifiers.new('ch','NODES').node_group=b.chamber_group(mat)
o=b.mesh_obj('out',[],[],coll);ng=b.cavity_group(cu,pts,2.5,1,mat);o.modifiers.new('gn','NODES').node_group=ng
out=next(n for n in ng.nodes if n.type=='GROUP_OUTPUT')
for name in ['Chambers + tunnels + shafts','Variable radius paths','Connected traversable cavity']:
 n=ng.nodes[name];ng.links.new(n.outputs[0],out.inputs['Geometry'])
 bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 v=np.array([v.co[:] for v in me.vertices]);print(name,len(v),len(me.polygons),v.min(0),v.max(0),flush=True);ev.to_mesh_clear()
tube=ng.nodes['Variable radius paths'];r=ng.nodes.new('GeometryNodeInputRadius');ng.links.new(r.outputs[0],tube.inputs['Scale'])
for name in ['Variable radius paths','Connected traversable cavity']:
 n=ng.nodes[name];ng.links.new(n.outputs[0],out.inputs['Geometry']);bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();v=np.array([v.co[:] for v in me.vertices]);print('WITH RADIUS',name,len(v),len(me.polygons),v.min(0),v.max(0),flush=True);ev.to_mesh_clear()
ng.nodes['Sparse volume per network'].inputs['Interior Band Width'].default_value=100
for threshold in (.1,.5):
 ng.nodes['Connected traversable cavity'].inputs['Threshold'].default_value=threshold
 bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();v=np.array([v.co[:] for v in me.vertices]);print('BAND 100 threshold',threshold,len(v),len(me.polygons),v.min(0),v.max(0),flush=True);ev.to_mesh_clear()
