import bpy, math, os, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT=r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\starter-equipment'
os.makedirs(OUT,exist_ok=True)
s=bpy.context.scene
s.frame_set(1)
if bpy.context.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
assert 'EQUIPMENT | Belt and four docks' not in bpy.data.collections
def coll(n):
 c=bpy.data.collections.new(n);s.collection.children.link(c);return c
beltcol=coll('EQUIPMENT | Belt and four docks'); toolcol=coll('EQUIPMENT | Separate tools'); guidecol=coll('EQUIPMENT | Grip and stow sockets')
C=beltcol
def empty(n,loc=(0,0,0),parent=None):
 o=bpy.data.objects.new(n,None);C.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.025;o.parent=parent;o.location=loc;return o
def mat(n,c,metal=0,rough=.5):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
navy=mat('KIT | Marine webbing',(.025,.047,.057),0,.85)
rubber=mat('KIT | Graphite grip',(.017,.023,.025),0,.68)
orange=mat('KIT | Safety ochre',(.85,.37,.047),.12,.36)
steel=mat('KIT | Satin stainless',(.38,.46,.48),.78,.32)
white=mat('KIT | Warm ivory',(.76,.79,.69),.05,.4)
glass=mat('KIT | Frosted sample polymer',(.22,.42,.44),.18,.27)
light=mat('KIT | Lens',(.53,.83,.87),.35,.16)
def finish(o,n,m,parent,bev=0):
 o.name=n
 for c in list(o.users_collection):c.objects.unlink(o)
 C.objects.link(o);o.parent=parent
 o.data.materials.append(m)
 if bev:
  b=o.modifiers.new('Soft manufactured edges','BEVEL');b.width=bev;b.segments=3
  b=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
 return o
def box(n,loc,dim,m,parent=None,bev=.002):
 bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);finish(o,n,m,parent,bev);o.location=loc;return o
def cyl(n,loc,r,depth,m,parent=None,r2=None,verts=32):
 bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r if r2 is None else r2,depth=depth)
 o=bpy.context.object;finish(o,n,m,parent,.001);o.location=loc
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o
def mesh(n,v,f,m,parent=None,bev=.001):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);C.objects.link(o);o.parent=parent;me.materials.append(m)
 if bev:b=o.modifiers.new('Edge radii','BEVEL');b.width=bev;b.segments=2
 return o
def ring(n,loc,rx,ry,t,h,m,parent=None,N=48):
 v=[]
 for z in [-h/2,h/2]:
  for inset in [0,t]:
   for i in range(N):a=2*math.pi*i/N;v.append((loc[0]+(rx-inset)*math.cos(a),loc[1]+(ry-inset)*math.sin(a),loc[2]+z))
 f=[]
 for i in range(N):
  j=(i+1)%N
  f.extend([(i,j,2*N+j,2*N+i),(N+j,N+i,3*N+i,3*N+j),(j,i,N+i,N+j),(2*N+i,2*N+j,3*N+j,3*N+i)])
 return mesh(n,v,f,m,parent)
def label(n,text,loc,size,parent,m=white):
 cu=bpy.data.curves.new(n,'FONT');cu.body=text;cu.size=size;cu.align_x='CENTER';cu.extrude=.00015
 o=bpy.data.objects.new(n,cu);C.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler=(math.pi/2,0,0);cu.materials.append(m);return o
root=empty('KIT_CONTROL | equipment_mode 0-3')
root['equipment_mode']=0;root.id_properties_ui('equipment_mode').update(min=0,max=3,description='0: all stowed / 1: flashlight right / 2: sample jar left / 3: hammer right + chisel left')
root['slots']='01 flashlight; 02 sample jar; 03 geology pair (one slot); 04 spare'
root['source_character']=bpy.data.filepath
root['units']='metres; character front -Y; tool mesh origins at palm grip centres'
waist=bpy.data.objects['ATTACH_Waist'];bpy.context.view_layer.update();root.parent=waist;root.matrix_parent_inverse=waist.matrix_world.inverted()
# Build a true closed belt from the evaluated jacket cross-section, not a bounding box.
o=bpy.data.objects['Jacket | continuous workwear'];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();tree=BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
N=96;v=[]
for z in [.991,1.049]:
 for extra in [.008,.016]:
  for i in range(N):
   a=2*math.pi*i/N;d=Vector((math.sin(a),-math.cos(a),0));hit=tree.ray_cast(Vector((0,0,max(z,1.02))),d,.35)[0]
   if hit is None:raise RuntimeError('Waist contour ray missed')
   hit.z=z
   v.append(tuple(hit+d*extra))
f=[]
for i in range(N):
 j=(i+1)%N;f.extend([(i,j,2*N+j,2*N+i),(N+j,N+i,3*N+i,3*N+j),(j,i,N+i,N+j),(2*N+i,2*N+j,3*N+j,3*N+i)])
belt=mesh('Belt | continuous fitted 58mm webbing',v,f,navy,root)
for zz in [.997,1.043]:
 # Contrasting narrow seams follow the same measured contour.
 pts=[]
 for i in range(N):
  a=2*math.pi*i/N;d=Vector((math.sin(a),-math.cos(a),0));h=tree.ray_cast(Vector((0,0,max(zz,1.02))),d,.35)[0];h.z=zz;pts.append(h+d*.0167)
 cu=bpy.data.curves.new('Belt seam','CURVE');cu.dimensions='3D';cu.bevel_depth=.0007;cu.bevel_resolution=1;sp=cu.splines.new('POLY');sp.points.add(N-1)
 for p,co in zip(sp.points,pts):p.co=(*co,1)
 sp.use_cyclic_u=True;o=bpy.data.objects.new('Belt | edge stitching',cu);C.objects.link(o);o.parent=root;cu.materials.append(white)
box('Buckle | stainless frame',(0,-.143,1.02),(.042,.012,.051),steel,root,.004)
box('Buckle | quick release',(0,-.152,1.02),(.031,.009,.038),rubber,root,.003)
box('Buckle | orange latch',(0,-.158,1.02),(.012,.005,.024),orange,root)
slots={}
for num,ang,width,title in [(1,-28,.062,'LIGHT'),(2,28,.080,'SAMPLE'),(3,-76,.108,'GEO'),(4,76,.069,'SPARE')]:
 a=math.radians(ang);d=Vector((math.sin(a),-math.cos(a),0));h=tree.ray_cast(Vector((0,0,1.02)),d,.35)[0];pos=h+d*.028
 dock=empty('SLOT_%02d | %s'%(num,title),pos,root);dock.rotation_euler.z=a;slots[num]=dock;dock['inventory_slot']=num;dock['capacity']=1;dock['contents']='Hammer + Chisel' if num==3 else title
 box('Slot %02d | backplate'%num,(0,0,-.037),(width,.014,.142),navy,dock,.008)
 for x in [-width/2+.008,width/2-.008]:
  box('Slot %02d | raised side rail'%num,(x,-.021,-.053),(.011,.042,.103),rubber,dock,.003)
 box('Slot %02d | bottom stop'%num,(0,-.023,-.105),(width,.049,.014),rubber,dock,.003)
 box('Slot %02d | retention band'%num,(0,-.047,-.029),(width,.009,.026),navy,dock,.003)
 box('Slot %02d | numbered tab'%num,(0,-.013,.020),(width*.78,.010,.026),orange,dock,.002)
 label('Slot %02d | number'%num,'%02d'%num,(0,-.019,.013),.017,dock)
 for x in [-width/2+.011,width/2-.011]:
  riv=cyl('Slot %02d | fastener'%num,(x,-.01,-.091),.0035,.004,steel,dock,verts=12);riv.rotation_euler.x=math.pi/2
 if num==4:label('Spare dock label','SPARE',(0,-.009,-.067),.011,dock)
C=guidecol
def toolroot(name,slot,offset,hand,mode):
 dock=empty('STOW | '+name,offset,slots[slot])
 grip=empty('EQUIP | '+name+' | '+hand,parent=bpy.data.objects['ATTACH_Hand.'+hand]);grip.rotation_euler.x=-math.pi/2
 grip['axes']='tool +Z along socket +Y (across palm); grip origin at palm centre'
 o=empty('TOOL | '+name)
 c=o.constraints.new('COPY_TRANSFORMS');c.name='Belt placement';c.target=dock
 c=o.constraints.new('COPY_TRANSFORMS');c.name='Hand placement';c.target=grip
 dr=c.driver_add('influence').driver;dr.expression='1 if mode == %d else 0'%mode;var=dr.variables.new();var.name='mode';var.targets[0].id=root;var.targets[0].data_path='["equipment_mode"]'
 o['slot']=slot;o['hand']=hand;o['mode']=mode
 return o
fl=toolroot('Flashlight',1,(0,-.029,-.042),'R',1)
jar=toolroot('Sample container',2,(0,-.043,-.031),'L',2)
ham=toolroot('Geological hammer',3,(-.024,-.031,-.147),'R',3)
chi=toolroot('Chisel',3,(.031,-.035,-.014),'L',3)
C=toolcol
# Flashlight: sealed marine flashlight, stepped reflector and recessed lens.
cyl('Light | grip barrel',(0,0,0),.017,.114,rubber,fl)
for z in [-.045,-.033,-.021,.021,.033,.045]:ring('Light | grip rib',(0,0,z),.0188,.0188,.003,.004,navy,fl,N=24)
cyl('Light | tail seal',(0,0,-.065),.020,.017,orange,fl)
cyl('Light | head taper',(0,0,.072),.020,.04,orange,fl,r2=.031)
cyl('Light | bezel',(0,0,.099),.032,.018,rubber,fl)
cyl('Light | reflector',(0,0,.108),.027,.003,steel,fl)
cyl('Light | recessed lens',(0,0,.110),.023,.002,light,fl)
ring('Light | protective lip',(0,0,.113),.030,.030,.005,.007,steel,fl)
box('Light | power switch',(0,-.018,.017),(.012,.007,.024),orange,fl,.004)
box('Light | pocket clip',(0,.021,-.003),(.008,.004,.070),steel,fl,.001)
# Sample jar: wide stable vessel with sealed screw lid, visible measurement panel.
cyl('Sample | polymer vessel',(0,0,0),.031,.109,glass,jar)
cyl('Sample | base bumper',(0,0,-.056),.034,.011,rubber,jar)
cyl('Sample | neck seal',(0,0,.055),.032,.008,rubber,jar)
cyl('Sample | screw lid',(0,0,.068),.036,.020,orange,jar)
for i in range(16):
 a=2*math.pi*i/16;o=box('Sample | lid knurl',(.035*math.cos(a),.035*math.sin(a),.068),(.004,.006,.015),rubber,jar,.0008);o.rotation_euler.z=a
box('Sample | label panel',(0,-.031,0),(.040,.002,.049),white,jar,.002)
label('Sample | identifier','N-01',(0,-.033,.007),.012,jar,navy)
label('Sample | volume','120 ml',(0,-.033,-.010),.008,jar,navy)
for z in [-.034,-.022,-.010,.002,.014,.026]:box('Sample | graduation',(.022,-.025,z),(.009,.003,.0015),white,jar,.0002)
# Hammer: reference proportions 335 x 170 mm; continuous forged pick silhouette.
cyl('Hammer | ergonomic rubber handle',(0,0,-.007),.019,.176,rubber,ham,r2=.014,verts=16)
cyl('Hammer | pommel',(0,0,-.094),.020,.015,rubber,ham,r2=.019,verts=16)
box('Hammer | ochre grip insert',(0,-.016,.003),(.024,.005,.142),orange,ham,.009)
for z in [-.064,-.042,-.020,.002,.024]:box('Hammer | finger traction',(0,-.019,z),(.020,.003,.003),rubber,ham,.001)
cyl('Hammer | ferrule',(0,0,.086),.015,.011,steel,ham,verts=16)
outline=[(-.011,.087),(-.012,.184),(-.021,.202),(-.038,.207),(-.060,.202),(-.062,.227),(-.036,.232),(.002,.232),(.043,.227),(.076,.220),(.108,.211),(.077,.213),(.037,.214),(.015,.206),(.009,.184),(.010,.087)]
vv=[(x,y,z) for y in [-.009,.009] for x,z in outline];L=len(outline);ff=[tuple(range(L-1,-1,-1)),tuple(range(L,2*L))]+[(i,(i+1)%L,(i+1)%L+L,i+L) for i in range(L)]
mesh('Hammer | forged head and pick',vv,ff,steel,ham,.002)
box('Hammer | striking face',(-.061,0,.216),(.006,.025,.026),steel,ham,.001)
# Chisel is a genuinely separate physical object, with a hand guard and wedge blade.
cyl('Chisel | rubber grip',(0,0,0),.017,.105,rubber,chi,r2=.020,verts=16)
box('Chisel | safety insert',(0,-.017,.001),(.019,.004,.083),orange,chi,.006)
for z in [-.030,-.014,.002,.018,.034]:box('Chisel | traction',(0,-.020,z),(.017,.003,.003),rubber,chi,.001)
cyl('Chisel | hand guard',(0,0,.058),.043,.009,orange,chi,verts=24)
cyl('Chisel | strike cap',(0,0,.073),.011,.020,steel,chi,verts=12)
cyl('Chisel | hexagonal shaft',(0,0,-.126),.010,.150,orange,chi,verts=6)
vv=[(-.011,-.007,-.191),(.011,-.007,-.191),(.011,.007,-.191),(-.011,.007,-.191),(-.012,-.001,-.211),(.012,-.001,-.211),(.012,.001,-.211),(-.012,.001,-.211)]
mesh('Chisel | hardened wedge',vv,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],steel,chi,.0007)
# Consolidate each physical tool to one multi-material mesh, preserving grip-centred origins.
for rt in [fl,jar,ham,chi]:
 parts=[o for o in list(toolcol.objects) if o.parent==rt]
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts:o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.convert(target='MESH');bpy.ops.object.join();o=bpy.context.object;o.name='MESH | '+rt.name.split(' | ')[1]
 # Origin-to-root without disturbing geometry.
 bpy.context.view_layer.update();M=o.matrix_world.copy();target=rt.matrix_world.copy();o.data.transform(target.inverted()@M);o.matrix_world=target
 o['grip_origin']='Local origin = palm centre; +Z = shaft / lens axis'
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.02);bpy.ops.object.mode_set(mode='OBJECT')
# Explicit preview states driven by one keyframed integer, no duplicate tools.
for fr,mode in [(1,0),(24,0),(25,1),(44,1),(45,0),(74,0),(75,2),(89,2),(90,3),(135,3),(145,0)]:
 root['equipment_mode']=mode;root.keyframe_insert(data_path='["equipment_mode"]',frame=fr)
root['preview_frames']='1 = stowed; 25 = flashlight right; 75 = sample left; 95/115/135 = geological pair'
for fr,name in [(75,'SAMPLE CONTAINER LEFT'),(145,'ALL TOOLS STOWED')]:s.timeline_markers.new(name,frame=fr)
# Product camera; original character cameras and character meshes retained.
C=guidecol
def camera(n,pos,target,ortho):
 ca=bpy.data.cameras.new(n);ob=bpy.data.objects.new(n,ca);C.objects.link(ob);ob.location=pos;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ca.type='ORTHO';ca.ortho_scale=ortho;return ob
cam=camera('CAM | Equipment fitted',(.95,-2.5,1.55),(0,-.035,1.00),.79)
s.camera=cam;s.render.engine='CYCLES';s.cycles.samples=24
s.render.resolution_x=1500;s.render.resolution_y=1100;s.render.resolution_percentage=100
s.frame_set(1);bpy.context.view_layer.update()
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT');root.select_set(True);bpy.context.view_layer.objects.active=root
s.render.filepath=os.path.join(OUT,'Equipment_Fitted.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'Odysseyus_Starter_Equipment_v01.blend'))
result={'file':bpy.data.filepath,'slots':len(slots),'tools':[o.name for o in toolcol.objects],'belt_vertices':len(belt.data.vertices)}

