import bpy,bmesh,math,os,json
from mathutils import Vector
s=bpy.context.scene;r=bpy.data.objects['Crew_RIG'];out=os.path.dirname(bpy.data.filepath)
assert not bpy.data.objects['Glove | continuous anatomical mesh.L'].get('wrist_revision')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,'Odysseyus_Starter_Equipment_v02.blend'))
s.frame_set(1);r.data.pose_position='REST';bpy.context.view_layer.update()
body=bpy.data.collections['CREW | Export meshes']
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def weights(o,indices,side,t):
 for g in o.vertex_groups:g.remove(indices)
 for n,w in [('Hand.'+side,t),('Forearm.'+side,1-t)]:
  g=o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
  if w>1e-7:g.add(indices,w,'REPLACE')
for side,sgn in [('L',1),('R',-1)]:
 b=r.data.bones['Hand.'+side];wr=b.head_local.copy();d=(b.tail_local-wr).normalized();p=Vector((0,-1,0));p=(p-d*p.dot(d)).normalized();u=sgn*d.cross(p).normalized()
 def W(x,y,z):return wr+u*x+d*y+p*z
 glove=bpy.data.objects['Glove | continuous anatomical mesh.'+side]
 # Keep palm/fingers intact; thicken the anatomical wrist and extend its welded surface.
 for v in glove.data.vertices:
  q=v.co-wr;x,y,z=q.dot(u),q.dot(d),q.dot(p)
  if y<.019:
   thick=1.72 if y<-.005 else 1.72-(1.72-1.18)*smooth((y+.006)/.024)
   v.co=W(x,y,z*thick)
 bm=bmesh.new();bm.from_mesh(glove.data);bm.verts.ensure_lookup_table()
 cap=next(f for f in bm.faces if len(f.verts)==20 and all(abs((v.co-wr).dot(d)+.016)<.0001 for v in f.verts))
 ring=list(cap.verts);coords=[((v.co-wr).dot(u),(v.co-wr).dot(p)) for v in ring]
 bmesh.ops.delete(bm,geom=[cap],context='FACES_ONLY')
 prev=ring
 for y,rx,rz in [(-.027,.0315,.024),(-.042,.033,.026),(-.060,.035,.029),(-.080,.036,.030)]:
  new=[]
  for x,z in coords:
   a=math.atan2(z/.022,x/.030);new.append(bm.verts.new(W(rx*math.cos(a),y,rz*math.sin(a))))
  for i in range(len(prev)):
   j=(i+1)%len(prev);f=bm.faces.new((prev[i],prev[j],new[j],new[i]));f.material_index=0
  prev=new
 bm.faces.new(list(reversed(prev))).material_index=0
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(glove.data);bm.free()
 for v in glove.data.vertices:
  y=(v.co-wr).dot(d)
  if y<.019:weights(glove,[v.index],side,smooth((y+.065)/.084))
 for m in glove.modifiers:
  if m.type=='ARMATURE':m.use_deform_preserve_volume=True
 glove['wrist_revision']='v02: welded oval wrist, extended under cuff, graded forearm/hand weights'
 # Bring the closed sleeve end back inside the cuff; taper over 12 cm of forearm.
 jacket=bpy.data.objects['Jacket | continuous workwear']
 for v in jacket.data.vertices:
  q=v.co-wr;x,y,z=q.dot(u),q.dot(d),q.dot(p)
  if -.12<y<.015 and q.length<.145:
   t=smooth((y+.12)/.12);v.co=W(x*(1-.12*t),y-.031*t,z*(1-.20*t))
 for v in jacket.data.vertices:
  q=v.co-wr;x,y,z=q.dot(u),q.dot(d),q.dot(p)
  if -.078<y<.01 and q.length<.11:
   t=max(0,min(1,(y+.071)/.049));rx=.0398*(1-t)+.034*t-.002;rz=.0338*(1-t)+.0255*t-.002;radius=math.sqrt((x/rx)**2+(z/rz)**2)
   if radius>1:x/=radius;z/=radius
   v.co=W(x,y,z);weights(jacket,[v.index],side,smooth((y+.065)/.084))
 for m in jacket.modifiers:
  if m.type=='ARMATURE':m.use_deform_preserve_volume=True
 # Replace projected, uneven cuffs with tailored elliptical fabric bands.
 def band(name,profile,material):
  o=bpy.data.objects[name+'.'+side];o.modifiers.clear();o.vertex_groups.clear()
  vs=[];fs=[];N=48
  for y,rx,rz in profile:
   for i in range(N):a=2*math.pi*i/N;vs.append(W(rx*math.cos(a),y,rz*math.sin(a)))
  for j in range(len(profile)-1):
   for i in range(N):a=j*N+i;b=j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
  me=bpy.data.meshes.new(name+' tailored surface.'+side);me.from_pydata(vs,[],fs);me.materials.append(bpy.data.materials[material]);o.data=me
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
  for v in me.vertices:weights(o,[v.index],side,smooth(((v.co-wr).dot(d)+.065)/.084))
  for f in me.polygons:f.use_smooth=True
  md=o.modifiers.new('Smooth tailored cuff','SUBSURF');md.levels=2
  md=o.modifiers.new('Crew skin','ARMATURE');md.object=r;md.use_deform_preserve_volume=True
  md=o.modifiers.new('Folded fabric thickness','SOLIDIFY');md.thickness=.0012;md.offset=-1
  for key in ['cloth_target','surface_offset_m']:
   if key in o:del o[key]
  return o
 band('Fitted sleeve cuff',[(-.071,.0398,.0338),(-.069,.0397,.0337),(-.060,.0382,.0318),(-.045,.0362,.0292),(-.028,.0344,.0262),(-.024,.0340,.0255),(-.022,.0340,.0255)],'02 | Marine navy twill')
 band('Sewn wrist tape',[(-.067,.03965,.03365),(-.066,.0395,.0335),(-.063,.0390,.0330),(-.062,.03885,.03285)],'05 | Muted reflective tape')
 # UV unwrap changed objects, preserving all tool UVs and all fingertip positions.
 for o in [glove,bpy.data.objects['Fitted sleeve cuff.'+side],bpy.data.objects['Sewn wrist tape.'+side]]:
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.015);bpy.ops.object.mode_set(mode='OBJECT')
r.data.pose_position='POSE';s.frame_set(95);bpy.context.view_layer.update()
s.camera=bpy.data.objects['CAM | Equipment in hands']
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result={'file':bpy.data.filepath,'updated':['both glove wrists','both sleeve ends','both fitted cuffs','both wrist tapes']}
