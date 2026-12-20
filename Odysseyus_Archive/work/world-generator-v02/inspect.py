import bpy,json,collections
for s in bpy.data.scenes:
 if not s.camera:continue
 bpy.context.window.scene=s;d=bpy.context.evaluated_depsgraph_get();counts=collections.Counter();near=collections.Counter();examples=[]
 for i in d.object_instances:
  if not i.is_instance:continue
  name=i.object.original.name;cat=name.split('_')[0];counts[cat]+=1
  distance=(i.matrix_world.translation-s.camera.location).length
  if distance<40:
   near[cat]+=1
   if len(examples)<8:examples.append((name,distance,list(i.matrix_world.to_scale())))
 print('SCENE_INSTANCES',s.name,dict(counts),'NEAR40',dict(near),'EXAMPLES',examples,flush=True)
print('ASSET_DIMS',[(o.name,list(o.dimensions),list(o.scale)) for o in bpy.data.objects if o.name.startswith(('BSH_Upper_Olive_01','LGL_FanCoral_01','Placement study rock'))],flush=True)
