import bpy,bmesh,json,os
from mathutils.bvhtree import BVHTree
OUT=r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\crew-body-v02'
s=bpy.context.scene;r=bpy.data.objects['Crew_RIG'];body=bpy.data.collections['CREW | Export meshes']
report={'version':'v02','hands':{},'weight_errors':0,'unweighted_vertices':0,'maximum_influences':0,'surface_tests':[],'pose_tests':[]}
for o in body.objects:
    if o.type!='MESH':continue
    for v in o.data.vertices:
        w=[g.weight for g in v.groups if g.weight>1e-7]
        report['weight_errors']+=abs(sum(w)-1)>.001;report['unweighted_vertices']+=not bool(w);report['maximum_influences']=max(report['maximum_influences'],len(w))
    if 'anatomical mesh' in o.name:
        bm=bmesh.new();bm.from_mesh(o.data);unseen=set(bm.verts);components=0
        while unseen:
            stack=[unseen.pop()];components+=1
            while stack:
                v=stack.pop()
                for e in v.link_edges:
                    n=e.other_vert(v)
                    if n in unseen:unseen.remove(n);stack.append(n)
        report['hands'][o.name]={'connected_components':components,'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'boundary_edges':sum(e.is_boundary for e in bm.edges),'base_vertices':len(bm.verts),'base_faces':len(bm.faces)};bm.free()
for frame in [1,25,50,70,95,115,135]:
    s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();trees={}
    for target in ['Jacket | continuous workwear','Trousers | seamless skinned workwear']:
        o=bpy.data.objects[target];ev=o.evaluated_get(dg);me=ev.to_mesh();trees[target]=BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    distances={}
    for o in body.objects:
        if 'cloth_target' not in o:continue
        ev=o.evaluated_get(dg);me=ev.to_mesh();tree=trees[o['cloth_target']];ds=[tree.find_nearest(o.matrix_world@v.co)[3] for v in me.vertices];distances[o.name]=max(ds);ev.to_mesh_clear()
    report['surface_tests'].append({'frame':frame,'maximum_gap_m':max(distances.values()),'objects':distances})
    report['pose_tests'].append({'frame':frame,'wrist_error_m':max((r.pose.bones['Hand.'+a].head-r.pose.bones['CTRL_Hand.'+a].head).length for a in ['L','R']),'socket_error_m':max((bpy.data.objects['ATTACH_Hand.'+a].matrix_world.translation-r.pose.bones['Socket_Hand.'+a].head).length for a in ['L','R'])})
report['removed_meshes_remaining']=[o.name for o in body.objects if o.name.startswith(('Belt','Buckle','Utility pouch','Tool loop','Crew ID','ODYSSEYUS embroidered','PROXY'))]
report['tool_objects_remaining']=[o.name for o in s.objects if o.name.startswith('PROXY')]
assert not report['weight_errors'] and not report['unweighted_vertices']
assert not report['removed_meshes_remaining'] and not report['tool_objects_remaining']
assert all(a['connected_components']==1 and a['nonmanifold_edges']==0 for a in report['hands'].values())
assert max(a['maximum_gap_m'] for a in report['surface_tests'])<.0035
assert max(a['wrist_error_m'] for a in report['pose_tests'])<.002
assert max(a['socket_error_m'] for a in report['pose_tests'])<.00001
s.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for o in list(body.objects)+list(bpy.data.collections['CREW | Skeleton and sockets'].objects):o.hide_set(False);o.select_set(True)
bpy.context.view_layer.objects.active=r
bpy.ops.export_scene.fbx(filepath=OUT+'/Odysseyus_Crew_Body_v02.fbx',use_selection=True,object_types={'ARMATURE','MESH','EMPTY'},axis_forward='-Z',axis_up='Y',apply_unit_scale=True,add_leaf_bones=False,use_armature_deform_only=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.0,use_mesh_modifiers=True)
report['fbx_bytes']=os.path.getsize(OUT+'/Odysseyus_Crew_Body_v02.fbx')
with open(OUT+'/validation.json','w',encoding='utf-8') as f:json.dump(report,f,indent=2)
for o in bpy.data.collections['STUDIO | Not exported'].objects:
    if o.type=='LIGHT' or o.name=='Studio floor':o.hide_set(True)
s.camera=bpy.data.objects['CAM | Crew three quarter'];s.render.resolution_x=1200;s.render.resolution_y=1200
bpy.ops.object.select_all(action='DESELECT');r.select_set(True);bpy.context.view_layer.objects.active=r
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.region_3d.view_distance=2.7;sp.region_3d.view_location=(0,0,.85);sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion();sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.overlay.show_extras=False
tx=bpy.data.texts.get('START HERE | Crew controls') or bpy.data.texts.new('START HERE | Crew controls');tx.clear();tx.write(open(OUT+'/README.md',encoding='utf-8').read())
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/Odysseyus_Crew_Body_v02.blend')
result={'hands':report['hands'],'weights_ok':not report['weight_errors'],'max_surface_gap_mm':max(a['maximum_gap_m'] for a in report['surface_tests'])*1000,'max_wrist_error_mm':max(a['wrist_error_m'] for a in report['pose_tests'])*1000,'removed_geometry_absent':True,'fbx_bytes':report['fbx_bytes'],'file':bpy.data.filepath}
