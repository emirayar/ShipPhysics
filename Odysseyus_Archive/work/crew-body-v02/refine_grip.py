import bpy,math
from mathutils import Vector,Matrix,Quaternion
s=bpy.context.scene;r=bpy.data.objects['Crew_RIG']
axes={}
for side,sgn in [('L',1),('R',-1)]:
    b=r.data.bones['Hand.'+side];wr=b.head_local.copy();d=(b.tail_local-wr).normalized();p=Vector((0,-1,0));p=(p-d*p.dot(d)).normalized();u=sgn*d.cross(p).normalized();axes[side]=(wr,u,d,p)
# Align attachment origins with the new, wider glove grip volume.
s.frame_set(1);bpy.ops.object.select_all(action='DESELECT');r.select_set(True);bpy.context.view_layer.objects.active=r;bpy.ops.object.mode_set(mode='EDIT')
for side,(wr,u,d,p) in axes.items():
    b=r.data.edit_bones['Socket_Hand.'+side];b.head=wr+d*.107+p*.030;b.tail=b.head+u*.065
bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
for side in axes:
    obj=bpy.data.objects['ATTACH_Hand.'+side];obj.matrix_world=r.matrix_world@r.pose.bones['Socket_Hand.'+side].matrix
# Small CCD adjustment preserves the existing opposition and closes thumb toward index.
errors=[]
for fr in [25,95,115,135]:
    s.frame_set(fr);bpy.context.view_layer.update()
    for side in (['R'] if fr==25 else ['L','R']):
        wr,u,d,p=axes[side];hand=r.pose.bones['Hand.'+side];M=hand.matrix@hand.bone.matrix_local.inverted()
        target=M@(wr-u*.031+d*.105+p*.047)
        for _ in range(18):
            for j in [3,2,1]:
                pb=r.pose.bones[f'Thumb{j}.{side}'];tip=r.pose.bones['Thumb3.'+side].tail;h=pb.head.copy()
                a=tip-h;b=target-h
                if a.length<1e-6 or b.length<1e-6:continue
                q=a.rotation_difference(b)
                if q.angle>.20:q=Quaternion(q.axis,.20)
                mat=(q@pb.matrix.to_quaternion()).to_matrix().to_4x4();mat.translation=h;pb.matrix=mat;bpy.context.view_layer.update()
        for j in [1,2,3]:r.pose.bones[f'Thumb{j}.{side}'].keyframe_insert('rotation_quaternion')
        errors.append((fr,side,(r.pose.bones['Thumb3.'+side].tail-target).length))
s.frame_set(95);s.camera=bpy.data.objects['CAM | Grip close inspection'];s.render.resolution_x=1000;s.render.resolution_y=1000
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result={'thumb_target_errors_m':errors}
