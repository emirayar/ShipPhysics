import bpy, math, os, json, bmesh
from mathutils import Vector, Matrix
s=bpy.context.scene;out=os.path.dirname(bpy.data.filepath)
o=bpy.data.objects['MESH | Sample container'];bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001);bm.to_mesh(o.data);bm.free()
for n in ['EQUIP | Geological hammer | R','EQUIP | Flashlight | R']:
 bpy.data.objects[n].rotation_euler=(math.pi/2,0,0)
h=bpy.data.objects['EQUIP | Geological hammer | R'];h.rotation_euler=(h.rotation_euler.to_matrix()@Matrix.Rotation(math.pi,3,'Z')).to_euler()
for o in bpy.data.objects:
 if o.name.startswith('Slot 02 | retention band'):o.location.y=-.079
 if o.name.startswith('Slot 02 | raised side rail'):o.location.y=-.037;o.dimensions.y=.074
 if o.name.startswith('Slot 02 | bottom stop'):o.location.y=-.037;o.dimensions.y=.083
# Preserve the character's authored closed-hand pose.
s.frame_set(25)
rig=bpy.data.objects['Crew_RIG'];ctrl=rig.pose.bones['CTRL_Hand.R']
ctrl.rotation_quaternion=(0.6299775243,-0.3570350409,-0.4006941319,0.5613363981)
ctrl.keyframe_insert(data_path='rotation_quaternion',frame=25)
# Dedicated camera saved for the paired tool inspection.
name='CAM | Equipment in hands'
ob=bpy.data.objects.get(name)
if ob is None:
 ca=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,ca);bpy.data.collections['EQUIPMENT | Grip and stow sockets'].objects.link(ob)
ob.location=(-.9,-2.1,1.65);ob.rotation_euler=(Vector((0,-.43,1.27))-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.type='ORTHO';ob.data.ortho_scale=.86
cam=bpy.data.objects['CAM | Equipment fitted'];cam.location=(-1.1,-2.5,1.6);cam.rotation_euler=(Vector((0,-.02,.99))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.73
report={'file':bpy.data.filepath,'slot_count':len([o for o in s.objects if o.name.startswith('SLOT_')]),'tools':{},'states':[]}
for o in bpy.data.collections['EQUIPMENT | Separate tools'].objects:
 bm=bmesh.new();bm.from_mesh(o.data)
 report['tools'][o.name]={'dimensions_m':list(o.dimensions),'vertices':len(bm.verts),'triangles':sum(len(p.vertices)-2 for p in o.data.polygons),'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'uv_layers':len(o.data.uv_layers)};bm.free()
for fr in [1,25,75,95,115,135,145]:
 s.frame_set(fr);bpy.context.view_layer.update();mode=bpy.data.objects['KIT_CONTROL | equipment_mode 0-3']['equipment_mode'];errors={}
 for o in bpy.data.objects:
  if o.name.startswith('TOOL |'):
   target=o.constraints[1 if o['mode']==mode else 0].target
   errors[o.name]=max(abs(o.matrix_world[i][j]-target.matrix_world[i][j]) for i in range(4) for j in range(4))
 report['states'].append({'frame':fr,'mode':mode,'transform_errors':errors})
assert report['slot_count']==4 and len(report['tools'])==4
assert all(max(st['transform_errors'].values())<1e-5 for st in report['states'])
assert all(t['uv_layers']>0 and t['nonmanifold_edges']==0 for t in report['tools'].values())
with open(os.path.join(out,'validation.json'),'w',encoding='utf-8') as f:json.dump(report,f,indent=2)
s.frame_set(1);s.camera=cam
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.region_3d.view_perspective='PERSP';sp.region_3d.view_location=Vector((0,-.035,1.0));sp.region_3d.view_distance=1.04;sp.region_3d.view_rotation=(Vector((-.65,-2,1.48))-Vector((0,-.035,1.0))).to_track_quat('Z','Y');sp.overlay.show_overlays=False;sp.shading.type='MATERIAL'
s.render.filepath=os.path.join(out,'Equipment_Fitted.png')
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result=report

