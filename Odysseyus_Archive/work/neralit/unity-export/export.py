import bpy, json
from pathlib import Path
out=Path('C:/Users/emira/ShipPhysics/Assets/Ship/Neralit/Models')
out.mkdir(parents=True,exist_ok=True)
models=sorted([o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('NER_')],key=lambda o:o.name)
assert len(models)==6
report=[]
for o in models:
    bpy.ops.object.select_all(action='DESELECT')
    o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active=o
    o.location=(0,0,0)
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    zs=[v.co.z for v in o.data.vertices]
    for v in o.data.vertices: v.co.z-=min(zs)
    bpy.ops.export_scene.fbx(filepath=str(out/(o.name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,use_mesh_modifiers=True)
    report.append({'name':o.name,'dimensions':list(o.dimensions),'materials':[{'name':m.name,'color':list(m.diffuse_color)} for m in o.data.materials]})
Path(__file__).with_name('export-report.json').write_text(json.dumps(report,indent=2))
print('NERALIT EXPORT PASS: six original mineral meshes; no studio objects')
