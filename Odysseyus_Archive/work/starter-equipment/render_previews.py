import bpy,os
from mathutils import Vector
s=bpy.context.scene
out=os.path.dirname(bpy.data.filepath)
s.render.engine='CYCLES';s.cycles.samples=24
s.render.resolution_x=1500;s.render.resolution_y=1100;s.render.resolution_percentage=100
s.frame_set(1);s.camera=bpy.data.objects['CAM | Equipment fitted']
s.render.filepath=os.path.join(out,'Equipment_Fitted.png');bpy.ops.render.render(write_still=True)
s.frame_set(95)
cam=s.camera;cam.location=(-.9,-2.1,1.65);cam.rotation_euler=(Vector((0,-.43,1.27))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.86
s.render.filepath=os.path.join(out,'Equipment_Hands.png');bpy.ops.render.render(write_still=True)
