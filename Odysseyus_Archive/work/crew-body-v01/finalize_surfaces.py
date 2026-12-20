import bpy,math,bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree
r=bpy.data.objects['Crew_RIG'];s=bpy.context.scene;s.frame_set(1);r.data.pose_position='REST'
for side,sgn in [('L',1),('R',-1)]:
    o=bpy.data.objects['Shoulder gusset.'+side];o.location.x=sgn*.197;o.location.z=1.435;o.scale=(1,.95,.77)
    for name in ['Cuff.','Wrist tape.','Glove cuff.']:
        o=bpy.data.objects[name+side]
        for j in range(len(o.data.vertices)//16):
            vv=list(o.data.vertices)[j*16:(j+1)*16];c=sum((v.co for v in vv),Vector())/16
            for v in vv:
                v.co.y=c.y+(v.co.y-c.y)*1.55
                v.co.x=c.x+(v.co.x-c.x)*1.09
                v.co.z=c.z+(v.co.z-c.z)*1.09
for o in bpy.data.collections['CREW | Export meshes'].objects:
    if o.name.startswith('Zipper placket'):o.location.y=-.139
def weld(names,newname,voxel):
    obs=[bpy.data.objects[n] for n in names];coords=[];weights=[]
    for o in obs:
        for md in list(o.modifiers):
            if md.type=='ARMATURE':o.modifiers.remove(md)
        dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh()
        for v in me.vertices:
            coords.append(o.matrix_world@v.co)
            weights.append({o.vertex_groups[g.group].name:g.weight for g in v.groups})
        ev.to_mesh_clear()
    kd=KDTree(len(coords))
    for i,p in enumerate(coords):kd.insert(p,i)
    kd.balance()
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    # Apply garment subdivision before joining, retain the silhouette.
    for o in obs:
        bpy.context.view_layer.objects.active=o
        for md in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();o=bpy.context.object;o.name=newname
    md=o.modifiers.new('Weld garment seams','REMESH');md.mode='VOXEL';md.voxel_size=voxel;md.use_smooth_shade=True;bpy.ops.object.modifier_apply(modifier=md.name)
    md=o.modifiers.new('Relax cloth surface','SMOOTH');md.factor=.8;md.iterations=5;bpy.ops.object.modifier_apply(modifier=md.name)
    md=o.modifiers.new('Game surface reduction','DECIMATE');md.ratio=.4;bpy.ops.object.modifier_apply(modifier=md.name)
    o.vertex_groups.clear()
    for v in o.data.vertices:
        nearby=kd.find_n(o.matrix_world@v.co,4); ww={}
        for _,idx,dist in nearby:
            factor=1/max(dist,.0001)**2
            for bn,w in weights[idx].items():ww[bn]=ww.get(bn,0)+factor*w
        ranked=sorted(ww.items(),key=lambda a:a[1],reverse=True)[:4];total=sum(w for _,w in ranked)
        if total==0:ranked=[('Hips',1)];total=1
        for bn,w in ranked:
            g=o.vertex_groups.get(bn) or o.vertex_groups.new(name=bn);g.add([v.index],w/total,'REPLACE')
    md=o.modifiers.new('Crew deformation','ARMATURE');md.object=r;md.use_deform_preserve_volume=True
    for p in o.data.polygons:p.use_smooth=True
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.02);bpy.ops.object.mode_set(mode='OBJECT')
    return o
shell=bpy.data.objects['Jacket | shaped canvas shell']
bm=bmesh.new();bm.from_mesh(shell.data)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(shell.data);bm.free()
weld(['Jacket | shaped canvas shell','Sleeve.L','Sleeve.R','Shoulder gusset.L','Shoulder gusset.R'],'Jacket | continuous workwear',.006)
weld(['Trousers | pelvis','Trouser leg.L','Trouser leg.R'],'Trousers | seamless skinned workwear',.006)
r.data.pose_position='POSE'
# Lower chest and collar remain visible on look-down; forward eye offset prevents collar clipping.
for name in ['CAM | First person tools','CAM | First person look down']:bpy.data.objects[name].location.y=-.22
bpy.data.objects['CAM | First person look down'].rotation_euler=Vector((0,-.08716,-.99619)).to_track_quat('-Z','Y').to_euler()
s.camera=bpy.data.objects['CAM | Crew three quarter'];s.camera.data.ortho_scale=2.12
s.render.resolution_x=1200;s.render.resolution_y=1200
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result={'garments_welded':True}
