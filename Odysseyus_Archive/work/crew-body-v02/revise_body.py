"""Revision of the inspected v01 through Blender MCP. Preserved input required."""
import bpy,bmesh,math,os,json
from mathutils import Vector,Matrix,Quaternion
from mathutils.kdtree import KDTree
OUT=r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\crew-body-v02'
s=bpy.context.scene;r=bpy.data.objects['Crew_RIG'];body=bpy.data.collections['CREW | Export meshes']
frames=[1,25,50,70,95,115,135]
controls={}
for fr in frames:
    s.frame_set(fr);bpy.context.view_layer.update()
    controls[fr]={side:r.pose.bones['CTRL_Hand.'+side].matrix.copy() for side in ['L','R']}
s.frame_set(1);r.data.pose_position='REST'
removed=[]
prefixes=('Glove ','Chest pocket','Pocket flap','Reflective chest strip','Cargo pocket','Cargo flap','Knee reinforcement','Belt','Buckle','Utility pouch','Pouch flap','Tool loop','Zipper placket','Zip pull','Crew ID patch','ODYSSEYUS embroidered label')
for o in list(body.objects):
    if o.name.startswith(prefixes):removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
proxy=bpy.data.collections.get('PROXIES | Grip testing only')
if proxy:
    for o in list(proxy.objects):removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(proxy)
glove=bpy.data.materials['04 | Sand work glove'];rubber=bpy.data.materials['03 | Graphite rubber']
orange=bpy.data.materials['01 | Burnt orange canvas'];navy=bpy.data.materials['02 | Marine navy twill'];trim=bpy.data.materials['05 | Muted reflective tape']
glove.diffuse_color=(.32,.285,.22,1);glove.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=glove.diffuse_color
def objmesh(name,verts,faces,mats,weights,mi=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);body.objects.link(o)
    for mat in mats:me.materials.append(mat)
    for i,p in enumerate(me.polygons):p.use_smooth=True;p.material_index=mi[i] if mi else 0
    o.parent=r
    for i,ws in enumerate(weights):
        total=sum(ws.values())
        for bn,w in ws.items():
            if w>1e-8:
                vg=o.vertex_groups.get(bn) or o.vertex_groups.new(name=bn);vg.add([i],w/total,'REPLACE')
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    return o
def armature(o):
    md=o.modifiers.new('Crew skin','ARMATURE');md.object=r;md.use_deform_preserve_volume=True
def uv(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.015);bpy.ops.object.mode_set(mode='OBJECT')
# All garment trims are projected to actual cloth, then kept there after deformation.
targets={}
for ob in [bpy.data.objects['Jacket | continuous workwear'],bpy.data.objects['Trousers | seamless skinned workwear']]:
    kd=KDTree(len(ob.data.vertices))
    for v in ob.data.vertices:kd.insert(ob.matrix_world@v.co,v.index)
    kd.balance();targets[ob.name]=kd
def transfer(ob,p):
    kd=targets[ob.name];vals={}
    for co,idx,dist in kd.find_n(p,3):
        for g in ob.data.vertices[idx].groups:
            n=ob.vertex_groups[g.group].name;vals[n]=vals.get(n,0)+g.weight/max(dist,.0001)**2
    vals=dict(sorted(vals.items(),key=lambda a:a[1],reverse=True)[:4]);tot=sum(vals.values());return {k:v/tot for k,v in vals.items()}
def patch(name,target,center,size,mat,side=0,offset=.0013,nx=10,nz=12):
    verts=[];faces=[];ws=[];cx,cz=center;w,h=size
    for j in range(nz+1):
        v=j/nz;z=cz+(v-.5)*h
        # Gentle rounded corners, already subdivided before projection.
        width=w*(.88+.12*math.sin(math.pi*v)**.25)
        for i in range(nx+1):
            q=cx+(i/nx-.5)*width
            origin=Vector((q,-1,z)) if not side else Vector((side*1,q,z))
            direction=Vector((0,1,0)) if not side else Vector((-side,0,0))
            ok,hit,no,idx=target.ray_cast(origin,direction)
            if not ok:raise RuntimeError('Projection missed '+name)
            point=hit+no*offset;verts.append(point);ws.append(transfer(target,hit))
    for j in range(nz):
        for i in range(nx):a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
    o=objmesh(name,verts,faces,[mat],ws);armature(o)
    md=o.modifiers.new('Follow cloth curvature','SHRINKWRAP');md.target=target;md.wrap_method='NEAREST_SURFACEPOINT';md.wrap_mode='ABOVE_SURFACE';md.offset=offset
    md=o.modifiers.new('Fabric thickness 0.6mm','SOLIDIFY');md.thickness=.0006;md.offset=-1
    o['cloth_target']=target.name;o['surface_offset_m']=offset;uv(o);return o
jacket=bpy.data.objects['Jacket | continuous workwear'];pants=bpy.data.objects['Trousers | seamless skinned workwear']
for side,sgn in [('L',1),('R',-1)]:
    patch('Flush chest pocket.'+side,jacket,(sgn*.105,1.337),(.092,.092),orange)
    patch('Pocket welt.'+side,jacket,(sgn*.105,1.378),(.084,.004),navy,offset=.0021,nz=2)
    patch('Sewn reflective tape.'+side,jacket,(sgn*.11,1.421),(.103,.009),trim,offset=.0011,nz=2)
    patch('Flush cargo pocket.'+side,pants,(0,.757),(.100,.121),navy,side=sgn)
    patch('Cargo welt.'+side,pants,(0,.813),(.088,.004),rubber,side=sgn,offset=.002,nz=2)
    patch('Knee fabric reinforcement.'+side,pants,(sgn*.112,.538),(.112,.130),navy,offset=.001)
patch('Recessed front zipper',jacket,(0,1.247),(.010,.372),navy,offset=.0012,nx=2,nz=64)
patch('Small zipper pull',jacket,(0,1.412),(.007,.016),trim,offset=.0027,nx=2,nz=4)
# Hand design in an anatomical local frame: x=ulnar, y=distal, z=palmar.
handframes={};specs={}
for side,sgn in [('L',1),('R',-1)]:
    b=r.data.bones['Hand.'+side];wr=b.head_local.copy();d=(b.tail_local-wr).normalized();p=Vector((0,-1,0));p=(p-d*p.dot(d)).normalized();u=sgn*d.cross(p).normalized()
    handframes[side]=(wr,u,d,p)
    def W(q):return wr+u*q[0]+d*q[1]+p*q[2]
    fingers=[]
    for name,x,y,L,fan,width in [('Index',-.0345,.101,.078,-.008,.0112),('Middle',-.0115,.108,.086,-.001,.0116),('Ring',.012,.101,.079,.005,.0108),('Little',.0335,.087,.062,.011,.0092)]:
        pts=[Vector((x+fan*t,y+L*t,.004*t*t)) for t in [0,.45,.76,1]]
        fingers.append((name,pts,L,width,fan))
        for j in range(3):specs[f'{name}{j+1}.{side}']=(W(pts[j]),W(pts[j+1]))
    thumb=[Vector((-.034,.036,0)),Vector((-.058,.052,.007)),Vector((-.074,.078,.014)),Vector((-.080,.100,.017))]
    for j in range(3):specs[f'Thumb{j+1}.{side}']=(W(thumb[j]),W(thumb[j+1]))
    handframes[side]=(wr,u,d,p,fingers,thumb)
bpy.ops.object.select_all(action='DESELECT');r.select_set(True);bpy.context.view_layer.objects.active=r;bpy.ops.object.mode_set(mode='EDIT')
for bn,(h,t) in specs.items():
    b=r.data.edit_bones[bn];b.head=h;b.tail=t;b.roll=0
bpy.ops.object.mode_set(mode='OBJECT')
for side in ['L','R']:
    wr,u,d,p,fingers,thumb=handframes[side]
    def W(q):return wr+u*q[0]+d*q[1]+p*q[2]
    verts=[];faces=[];ws=[];mis=[]
    def add(q,w):verts.append(W(q));ws.append(w);return len(verts)-1
    def face(ids,mat=0):faces.append(tuple(ids));mis.append(mat)
    def bridge(a,b):
        for k in range(8):face((a[k],a[(k+1)%8],b[(k+1)%8],b[k]),1 if k in [3,4,5] else 0)
    rows=[-.016,-.006,.018,.041,.065,.084,.098]
    widths=[.030,.031,.036,.043,.046,.047,.046]
    cols=[-.046,-.0345,-.023,-.0115,0,.012,.024,.0335,.043]
    endy=[.091,.101,.094,.108,.095,.101,.087,.087,.074]
    grid={};mid={}
    for j,(y,width) in enumerate(zip(rows,widths)):
        for i,c in enumerate(cols):
            x=c/.046*width;yy=y if j<6 else endy[i]
            # The convex dorsal arch and fuller thenar/palmar side avoid a box palm.
            arch=math.sqrt(max(0,1-(x/(width*1.13))**2))
            thick=(.013+.004*math.sin(max(0,y)/.11*math.pi))*arch
            weight={'Hand.'+side:1}
            if j==6:
                if i%2:weight={'Hand.'+side:.55,fingers[i//2][0]+'1.'+side:.45}
                else:weight={'Hand.'+side:1}
            for surf in [0,1]:
                zz=-thick if surf==0 else thick*.98+.003*math.sin(max(0,y)/.10*math.pi)
                grid[j,i,surf]=add((x,yy,zz),weight)
        for i in [0,8]:mid[j,i]=add((cols[i]/.046*width,y if j<6 else endy[i],0),{'Hand.'+side:1})
    for j in range(6):
        for i in range(8):
            for surf in [0,1]:face((grid[j,i,surf],grid[j,i+1,surf],grid[j+1,i+1,surf],grid[j+1,i,surf]),surf)
        for i in [0,8]:
            if i==0 and j in [2,3]:continue # thumb opening; connected ring below
            face((grid[j,i,0],grid[j+1,i,0],mid[j+1,i],mid[j,i]))
            face((mid[j,i],mid[j+1,i],grid[j+1,i,1],grid[j,i,1]),1)
    # Wrist cap, concealed inside attached cuff.
    face([grid[0,i,0] for i in range(9)]+[mid[0,8]]+[grid[0,i,1] for i in reversed(range(9))]+[mid[0,0]],1)
    shared={0:mid[6,0],8:mid[6,8]}
    for i in [2,4,6]:shared[i]=add((cols[i],endy[i],0),{'Hand.'+side:1})
    angles=[(-.76,-.70),(0,-1),(.76,-.70),(1,0),(.76,.70),(0,1),(-.76,.70),(-1,0)]
    for fi,(name,pts,L,width,fan) in enumerate(fingers):
        i=fi*2;a=[grid[6,i,0],grid[6,i+1,0],grid[6,i+2,0],shared[i+2],grid[6,i+2,1],grid[6,i+1,1],grid[6,i,1],shared[i]]
        for t,rad in [(.10,1),(.23,1.02),(.38,1.03),(.45,1.02),(.52,.94),(.66,.91),(.76,.91),(.83,.84),(.94,.76),(.99,.48),(1.015,.16)]:
            q=Vector((pts[0].x+fan*t,pts[0].y+L*t,.004*t*t));rr=width*rad
            if t<.36:w={name+'1.'+side:1}
            elif t<.54:
                f=(t-.36)/.18;w={name+'1.'+side:1-f,name+'2.'+side:f}
            elif t<.68:w={name+'2.'+side:1}
            elif t<.84:
                f=(t-.68)/.16;w={name+'2.'+side:1-f,name+'3.'+side:f}
            else:w={name+'3.'+side:1}
            if t==.10:w={name+'1.'+side:.78,'Hand.'+side:.22}
            b=[add(q+Vector((ax*rr,0,az*rr*.86)),w) for ax,az in angles];bridge(a,b);a=b
        face(a,1)
    # Thumb web: one welded surface from thenar region to a padded rounded tip.
    a=[grid[2,0,0],grid[3,0,0],grid[4,0,0],mid[4,0],grid[4,0,1],grid[3,0,1],grid[2,0,1],mid[2,0]]
    for j,t,rr in [(0,.50,.021),(0,.85,.018),(1,.12,.0165),(1,.40,.0155),(1,.78,.0148),(1,1,.0145),(2,.2,.0137),(2,.6,.0127),(2,.9,.010),(2,1.02,.004)]:
        q=thumb[j].lerp(thumb[j+1],t);td=(thumb[j+1]-thumb[j]).normalized();tu=Vector((td.y,-td.x,0)).normalized()
        w={f'Thumb{j+1}.{side}':1}
        if j==0:w={'Hand.'+side:1-t*.7,f'Thumb1.{side}':t*.7}
        elif t<.25:w={f'Thumb{j}.{side}':.4,f'Thumb{j+1}.{side}':.6}
        b=[add(q+tu*(ax*rr)+Vector((0,0,az*rr*.83)),w) for ax,az in angles];bridge(a,b);a=b
    face(a,1)
    o=objmesh('Glove | continuous anatomical mesh.'+side,verts,faces,[glove,rubber],ws,mis)
    armature(o);md=o.modifiers.new('Rounded glove and joint loops','SUBSURF');md.levels=2;md.render_levels=2
    o['topology']='Single connected quad surface: palm, four web spaces, thumb saddle and rounded digits'
    uv(o)
# New animation uses the existing arm targets and new anatomical finger rest axes.
old=r.animation_data.action;old.use_fake_user=True
r.animation_data.action=bpy.data.actions.new('Crew v02 | open, grip, reach');r.animation_data.action.use_fake_user=True
for pb in r.pose.bones:
    if any(pb.name.startswith(x) for x in ['Thumb','Index','Middle','Ring','Little']):pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0);pb.scale=(1,1,1)
r.data.pose_position='POSE'
for fr in frames:
    s.frame_set(fr)
    for side in ['L','R']:
        pb=r.pose.bones['CTRL_Hand.'+side];pb.matrix=controls[fr][side];pb.keyframe_insert('location');pb.keyframe_insert('rotation_quaternion');pb.keyframe_insert('scale')
        wr,u,d,p,_,_=handframes[side]
        grip=1 if fr in [95,115,135] or (fr==25 and side=='R') else (.32 if (fr==50 and side=='R') or (fr==70 and side=='L') else .10)
        # Axis rotates distal fingers toward the palm, identical anatomically on both sides.
        axis=d.cross(p).normalized()
        for f in ['Index','Middle','Ring','Little']:
            for j in range(1,4):
                pb=r.pose.bones[f'{f}{j}.{side}'];local=pb.bone.matrix_local.to_3x3().inverted()@axis
                pb.rotation_quaternion=Quaternion(local,grip*[.85,1.18,.84][j-1]);pb.keyframe_insert('rotation_quaternion')
        for j in range(1,4):
            pb=r.pose.bones[f'Thumb{j}.{side}'];local=pb.bone.matrix_local.to_3x3().inverted()@axis
            if j==1:
                td=(pb.bone.tail_local-pb.bone.head_local).normalized();want=(d*.028+u*.014+p*.025).normalized();delta=td.rotation_difference(want);rest=pb.bone.matrix_local.to_quaternion()
                pb.rotation_quaternion=Quaternion().slerp(rest.inverted()@delta@rest,grip*.8)
            else:pb.rotation_quaternion=Quaternion(local,grip*(.60 if j==2 else .65))
            pb.keyframe_insert('rotation_quaternion')
s.frame_set(1);bpy.context.view_layer.update()
r['asset']='Headless research-vessel crew | v02 — revised hands and flush pockets'
r['revision']='No tool belt, pouches, tools or name badge. Attachment bones retained.'
s.camera=bpy.data.objects['CAM | Crew three quarter'];s.render.resolution_x=1200;s.render.resolution_y=1200
for o in bpy.data.collections['STUDIO | Not exported'].objects:o.hide_set(False)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/Odysseyus_Crew_Body_v02.blend')
result={'file':bpy.data.filepath,'removed_count':len(removed),'meshes':len(body.objects),'hands':[{o.name:len(o.data.vertices)} for o in body.objects if 'anatomical' in o.name]}
