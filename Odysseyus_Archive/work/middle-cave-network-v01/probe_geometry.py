import bpy,numpy as np
for x in bpy.data.objects:
 if x.name.startswith('MIDDLE / ROCK '):
  for m in x.modifiers:m.show_viewport=False
o=bpy.data.objects['MIDDLE / VOID 00'];g=o.modifiers[0].node_group;go=next(n for n in g.nodes if n.type=='GROUP_OUTPUT')
print('SETTINGS',[(n.name,[(s.name,str(s.default_value)) for s in n.inputs if hasattr(s,'default_value')]) for n in g.nodes if n.bl_idname in ('GeometryNodeMeshToVolume','GeometryNodeVolumeToMesh','GeometryNodeCurveToMesh')],flush=True)
for kind in ('GeometryNodeObjectInfo','GeometryNodeCurveToMesh','GeometryNodeJoinGeometry','GeometryNodeSetPosition','GeometryNodeVolumeToMesh'):
 for n in g.nodes:
  if n.bl_idname!=kind:continue
  out=next((s for s in n.outputs if s.type=='GEOMETRY'),None)
  if not out:continue
  g.links.new(out,go.inputs['Geometry']);bpy.context.view_layer.update()
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
  v=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',v.ravel())
  print(n.name,len(v),len(m.polygons),v.min(0).tolist() if len(v) else None,v.max(0).tolist() if len(v) else None,flush=True)
  ev.to_mesh_clear()
