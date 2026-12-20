import bpy, math
from mathutils import Vector,Matrix,Quaternion
r=bpy.data.objects['Crew_RIG']; sc=bpy.context.scene; sc.frame_set(1)
body=bpy.data.collections['CREW | Export meshes']
# Correct sleeve loft seam winding across the elbow: use one continuous basis.
for side,sgn in [('L',1),('R',-1)]:
    ob=bpy.data.objects['Sleeve.'+side]
    # The first segment previously extrapolated only to t=.93, while t=1 used
    # the lower-arm tangent; even a short normal change produces a seam twist.
    for j in range(13):
        ring=list(ob.data.vertices)[j*16:(j+1)*16]
        c=sum((v.co for v in ring),Vector())/16
        radius=sum((v.co-c).length for v in ring)/16
        # Match each circumference to XZ lateral + Y depth, without a handedness flip.
        tangent=(r.data.bones['UpperArm.'+side].tail_local-r.data.bones['UpperArm.'+side].head_local).normalized() if j<6 else (r.data.bones['Forearm.'+side].tail_local-r.data.bones['Forearm.'+side].head_local).normalized()
        u=Vector((abs(tangent.z),0,sgn*abs(tangent.x))).normalized(); v=tangent.cross(u).normalized()
        for k,vert in enumerate(ring):
            a=2*math.pi*k/16;vert.co=c+u*(radius/0.94)*math.cos(a)+v*(radius/0.94*.88)*math.sin(a)
    # Shoulder cap fills the garment seam beneath the sleeve.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=r.data.bones['UpperArm.'+side].head_local)
    o=bpy.context.object;o.name='Shoulder gusset.'+side
    for co in list(o.users_collection):co.objects.unlink(o)
    body.objects.link(o);o.scale=(.087,.078,.082);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(bpy.data.materials['01 | Burnt orange canvas']);o.parent=r
    g=o.vertex_groups.new(name='UpperArm.'+side);g.add(list(range(len(o.data.vertices))),1,'REPLACE')
    md=o.modifiers.new('Crew deformation','ARMATURE');md.object=r
    for p in o.data.polygons:p.use_smooth=True
    bpy.data.objects['Knee reinforcement.'+side].location.y-=.017
    toe=bpy.data.objects['Toe cap.'+side];toe.scale=(1.04,1.13,1.18);toe.location.z+=.008;toe.location.y-=.009
    boot=bpy.data.objects['Boot upper.'+side]
    for v in boot.data.vertices:
        if v.co.z>.20:
            v.co.x=sgn*.113+(v.co.x-sgn*.113)*1.14
            v.co.y=.008+(v.co.y-.008)*1.14
for o in body.objects:
    for md in o.modifiers:
        if md.type=='ARMATURE':md.use_deform_preserve_volume=True
# Set exact palm basis, independent of Blender's auto bone roll.
def hand_target(side,pos):
    b=r.data.bones['Hand.'+side];d=(b.tail_local-b.head_local).normalized();sgn=1 if side=='L' else -1
    u=Vector((sgn*abs(d.z),0,abs(d.x))).normalized();z=u.cross(d).normalized();u=d.cross(z).normalized()
    source=Matrix((u,d,z)).transposed()
    du=Vector((0,0,-1 if side=='L' else 1));dd=Vector((0,-1,0));dz=du.cross(dd)
    dest=Matrix((du,dd,dz)).transposed()
    m=(dest@source.transposed()@b.matrix_local.to_3x3()).to_4x4();m.translation=Vector(pos)
    r.pose.bones['CTRL_Hand.'+side].matrix=m
def curl_fingers(side,amount):
    for name in ['Index','Middle','Ring','Little','Thumb']:
        for j in range(1,4):
            pb=r.pose.bones[f'{name}{j}.{side}'];pb.rotation_mode='QUATERNION'
            axis=pb.bone.matrix_local.to_3x3().inverted()@Vector((-1,0,0))
            pb.rotation_quaternion=Quaternion(axis,amount*[.95,1.35,1.22][j-1])
            if name=='Thumb':
                pb.rotation_quaternion=Quaternion(axis,amount*.55)
                if j==1:
                    b=pb.bone;td=(b.tail_local-b.head_local).normalized()
                    h=r.data.bones['Hand.'+side];d=(h.tail_local-h.head_local).normalized()
                    want=(h.head_local+d*.075+Vector((0,-.032,0))-b.head_local).normalized()
                    q=td.rotation_difference(want);local=b.matrix_local.to_quaternion()
                    pb.rotation_quaternion=Quaternion().slerp(local.inverted()@q@local,min(1,amount))
            pb.keyframe_insert('rotation_quaternion')
poses=[(1,None,None,0),(25,(-.23,-.34,1.22),None,1),(50,(-.205,-.09,1.04),None,.38),(70,None,(.205,-.09,1.04),.38),(95,(-.23,-.34,1.24),(.19,-.38,1.13),1),(115,(-.26,-.26,1.40),(.19,-.38,1.13),1),(135,(-.16,-.40,1.24),(.19,-.38,1.13),1)]
for fr,rp,lp,c in poses:
    sc.frame_set(fr)
    for side,pos in [('R',rp),('L',lp)]:
        pb=r.pose.bones['CTRL_Hand.'+side]
        if pos:hand_target(side,pos)
        else:pb.matrix=pb.bone.matrix_local.copy()
        pb.keyframe_insert('location');pb.keyframe_insert('rotation_quaternion');pb.keyframe_insert('scale');curl_fingers(side,c if pos else 0)
sc.timeline_markers.get('07 CONTROLLED STRIKE').name='07 HAMMER APPROACH'
sc.frame_set(95);sc.camera=bpy.data.objects['CAM | First person tools']
sc.render.resolution_x=1280;sc.render.resolution_y=960
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result={'refined':True}
