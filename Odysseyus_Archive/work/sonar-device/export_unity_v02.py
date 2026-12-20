import bpy, json
from pathlib import Path
from mathutils import Vector

out = Path(__file__).parent
collection = bpy.data.collections['SONAR_DEVICE']
bpy.ops.object.select_all(action='DESELECT')
for obj in collection.objects:
    obj.hide_set(False)
    obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects['Housing_Rear']
# Convert labels in this background session only; preserve the source blend.
for obj in list(collection.objects):
    if obj.type in {'FONT', 'CURVE'}:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target='MESH')
bpy.ops.object.select_all(action='DESELECT')
for obj in collection.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects['Sonar_Device_ROOT']
mats = []
for mat in bpy.data.materials:
    if mat.name == 'Studio_Backdrop':
        continue
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mat.node_tree else None
    mats.append({'name':mat.name,'color':list(bsdf.inputs['Base Color'].default_value) if bsdf else list(mat.diffuse_color),'metallic':bsdf.inputs['Metallic'].default_value if bsdf else 0,'roughness':bsdf.inputs['Roughness'].default_value if bsdf else .5})
(out/'unity_materials.json').write_text(json.dumps(mats,indent=2))
bpy.ops.export_scene.fbx(filepath=str(out/'Odysseyus_Sonar_Device_v02.fbx'),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',use_mesh_modifiers=True,bake_anim=False,add_leaf_bones=False)
points=[o.matrix_world@Vector(c) for o in collection.objects if o.type=='MESH' for c in o.bound_box]
print('EXPORT_RESULT='+json.dumps({'objects':len(collection.objects),'min':[min(p[i] for p in points) for i in range(3)],'max':[max(p[i] for p in points) for i in range(3)],'materials':mats}))

