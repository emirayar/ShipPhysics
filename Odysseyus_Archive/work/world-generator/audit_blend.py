import bpy,json
print('SCENES',[(s.name,s.collection.name) for s in bpy.data.scenes])
print('COLLECTIONS',[(c.name,[cc.name for cc in c.children],[o.name for o in c.objects][:5]) for c in bpy.data.collections if not c.name.startswith('INPUT')])
print('OBJECTS',[(o.name,list(o.keys())) for o in bpy.context.scene.objects if o.type=='MESH'][:12])
dep=bpy.context.evaluated_depsgraph_get()
print('INSTANCES',sum(i.is_instance for i in dep.object_instances))
for o in bpy.context.scene.objects:
 for mod in o.modifiers:
  if mod.type=='NODES':print('WARNINGS',o.name,[str(w) for w in mod.node_warnings])
