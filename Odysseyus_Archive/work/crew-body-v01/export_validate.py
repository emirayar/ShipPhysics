import bpy,json,os
from mathutils import Vector
OUT=r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\crew-body-v01'
s=bpy.context.scene;r=bpy.data.objects['Crew_RIG'];body=bpy.data.collections['CREW | Export meshes']
report={'blender':bpy.app.version_string,'bones':len(r.data.bones),'pose_tests':[],'unweighted_vertices':0,'bad_weight_sums':0,'max_influences':0,'mesh_objects':len(body.objects),'base_vertices':0,'evaluated_triangles':0}
for frame in [1,25,50,70,95,115,135]:
    s.frame_set(frame);bpy.context.view_layer.update()
    report['pose_tests'].append({'frame':frame,'max_wrist_target_error_m':max((r.pose.bones['Hand.'+a].head-r.pose.bones['CTRL_Hand.'+a].head).length for a in ['L','R']),'max_hand_socket_error_m':max((bpy.data.objects['ATTACH_Hand.'+a].matrix_world.translation-r.pose.bones['Socket_Hand.'+a].head).length for a in ['L','R'])})
s.frame_set(1)
for o in body.objects:
    if o.type!='MESH':continue
    report['base_vertices']+=len(o.data.vertices)
    for v in o.data.vertices:
        ws=[g.weight for g in v.groups if g.weight>1e-6]
        report['unweighted_vertices']+=not bool(ws)
        report['bad_weight_sums']+=abs(sum(ws)-1)>.001
        report['max_influences']=max(report['max_influences'],len(ws))
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();report['evaluated_triangles']+=len(me.loop_triangles);ev.to_mesh_clear()
report['forbidden_bones']=[b.name for b in r.data.bones if any(k in b.name.lower() for k in ['head','neck','hair','helmet','face'])]
report['rig_type']='Generic; no head or neck bones'
report['eye_height_m']=1.65;report['body_behind_eye_m']=.22
assert report['unweighted_vertices']==0 and report['bad_weight_sums']==0
assert not report['forbidden_bones']
assert max(p['max_wrist_target_error_m'] for p in report['pose_tests'])<.002
bpy.ops.object.select_all(action='DESELECT')
for o in list(body.objects)+list(bpy.data.collections['CREW | Skeleton and sockets'].objects):o.hide_set(False);o.select_set(True)
bpy.context.view_layer.objects.active=r
bpy.ops.export_scene.fbx(filepath=OUT+'/Odysseyus_Crew_Body_v01.fbx',use_selection=True,object_types={'ARMATURE','MESH','EMPTY'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,use_armature_deform_only=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.0,use_mesh_modifiers=True)
report['fbx_bytes']=os.path.getsize(OUT+'/Odysseyus_Crew_Body_v01.fbx')
with open(OUT+'/validation.json','w',encoding='utf-8') as f:json.dump(report,f,indent=2)
test=bpy.data.collections['PROXIES | Grip testing only'];test.hide_render=True
for o in test.objects:o.hide_set(True)
for o in bpy.data.collections['STUDIO | Not exported'].objects:
    if o.type=='LIGHT' or o.name=='Studio floor':o.hide_set(True)
s.frame_set(1);s.camera=bpy.data.objects['CAM | Crew three quarter'];s.render.resolution_x=1200;s.render.resolution_y=1200
bpy.ops.object.select_all(action='DESELECT');r.select_set(True);bpy.context.view_layer.objects.active=r
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_distance=2.8;a.spaces.active.region_3d.view_location=(0,0,.8)
        a.spaces.active.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion();a.spaces.active.shading.type='SOLID';a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.overlay.show_extras=False
readme=OUT+'/README.md'
if os.path.isfile(readme):
    tx=bpy.data.texts.get('START HERE | Crew controls') or bpy.data.texts.new('START HERE | Crew controls');tx.clear();tx.write(open(readme,encoding='utf-8').read())
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/Odysseyus_Crew_Body_v01.blend')
result=report
