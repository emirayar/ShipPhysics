"""Odysseyus headless crew body. Run through the connected Blender MCP.
All units are metres; front=-Y, up=Z. Rebuild only in a new/empty file.
"""
import bpy, math, os, json
from mathutils import Vector, Matrix, Quaternion
from math import sin, cos, pi
OUT = r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\crew-body-v01'
if len(bpy.context.scene.objects):
    raise RuntimeError('Open a new empty file in a separate MCP call before building.')
sc=bpy.context.scene
sc.name='ODYSSEYUS | Research crew'
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=32
sc.render.resolution_x=1400; sc.render.resolution_y=1400; sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Studio atmosphere'); sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.21,.28,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.4
sc.view_settings.view_transform='AgX'
bodycol=bpy.data.collections.new('CREW | Export meshes'); sc.collection.children.link(bodycol)
rigcol=bpy.data.collections.new('CREW | Skeleton and sockets'); sc.collection.children.link(rigcol)
testcol=bpy.data.collections.new('PROXIES | Grip testing only'); sc.collection.children.link(testcol)
studio=bpy.data.collections.new('STUDIO | Not exported'); sc.collection.children.link(studio)
def move(o,col):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
def mat(name,color,rough=.65,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    return m
orange=mat('01 | Burnt orange canvas',(.34,.105,.044))
navy=mat('02 | Marine navy twill',(.033,.067,.091))
dark=mat('03 | Graphite rubber',(.019,.026,.031),.82)
glove=mat('04 | Sand work glove',(.40,.32,.21),.86)
trim=mat('05 | Muted reflective tape',(.42,.49,.48),.4,.15)
metal=mat('06 | Brushed steel',(.20,.26,.28),.33,.75)
black=mat('07 | Belt webbing',(.025,.031,.036),.9)
label=mat('08 | Warm label',(.78,.75,.63))
for m in [orange,navy,glove,black]:
    n=m.node_tree.nodes; l=m.node_tree.links
    noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=200
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.13; bump.inputs['Distance'].default_value=.0007
    l.new(noise.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs['Normal'],n.get('Principled BSDF').inputs['Normal'])
ad=bpy.data.armatures.new('Crew skeleton'); rig=bpy.data.objects.new('Crew_RIG',ad); rigcol.objects.link(rig)
bpy.context.view_layer.objects.active=rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,parent=None,deform=True):
    b=ad.edit_bones.new(n); b.head=h; b.tail=t; b.use_deform=deform
    if parent: b.parent=ad.edit_bones[parent]
    return b
bone('Root',(0,0,0),(0,0,.18),deform=False)
bone('Hips',(0,0,.90),(0,0,1.04),'Root')
bone('Spine',(0,0,1.04),(0,0,1.24),'Hips')
bone('Chest',(0,0,1.24),(0,0,1.48),'Spine')
bone('Socket_Waist',(0,-.145,1.02),(0,-.22,1.02),'Hips',False)
points={}
for side,s in [('L',1),('R',-1)]:
    sh=Vector((s*.22,0,1.46)); el=Vector((s*.39,-.015,1.22)); wr=Vector((s*.50,-.045,.985))
    d=(wr-el).normalized(); u=Vector((s*abs(d.z),0,abs(d.x))).normalized(); v=d.cross(u).normalized()
    points[side]=(s,sh,el,wr,d,u,v)
    bone('Clavicle.'+side,(s*.055,0,1.455),sh,'Chest')
    bone('UpperArm.'+side,sh,el,'Clavicle.'+side)
    bone('Forearm.'+side,el,wr,'UpperArm.'+side)
    bone('Hand.'+side,wr,wr+d*.092,'Forearm.'+side)
    bone('CTRL_Hand.'+side,wr,wr+d*.092,'Root',False)
    bone('CTRL_Elbow.'+side,(s*.55,.35,1.24),(s*.55,.35,1.34),'Root',False)
    # Socket Y runs along the tool shaft, across the palm.
    pc=wr+d*.078+Vector((0,-.025,0))
    bone('Socket_Hand.'+side,pc,pc+u*.065,'Hand.'+side,False)
    bone('Socket_Belt.'+side,(s*.205,-.08,1.015),(s*.205,-.08,1.085),'Hips',False)
    for fi,(f,offset,length) in enumerate([('Index',-.030,.080),('Middle',-.009,.088),('Ring',.012,.080),('Little',.031,.064)]):
        p=wr+d*.089+u*offset
        for j,frac in enumerate([.44,.33,.23]):
            q=p+d*(length*frac)
            bone(f'{f}{j+1}.{side}',p,q,'Hand.'+side if j==0 else f'{f}{j}.{side}')
            p=q
    p=wr+d*.034-u*.034
    td=(d*.64-u*.77).normalized()
    for j,L in enumerate([.032,.028,.024]):
        q=p+td*L; bone(f'Thumb{j+1}.{side}',p,q,'Hand.'+side if j==0 else f'Thumb{j}.{side}'); p=q
    bone('Thigh.'+side,(s*.105,0,.94),(s*.112,-.018,.54),'Hips')
    bone('Shin.'+side,(s*.112,-.018,.54),(s*.113,0,.13),'Thigh.'+side)
    bone('Foot.'+side,(s*.113,0,.13),(s*.113,-.15,.065),'Shin.'+side)
    bone('Toe.'+side,(s*.113,-.15,.065),(s*.113,-.235,.065),'Foot.'+side)
bpy.ops.object.mode_set(mode='OBJECT'); rig.show_in_front=True; ad.display_type='OCTAHEDRAL'
def bind(o,weights):
    o.parent=rig
    mod=o.modifiers.new('Crew deformation','ARMATURE'); mod.object=rig
    for i,w in enumerate(weights):
        for name,val in w.items():
            if val>0:
                g=o.vertex_groups.get(name) or o.vertex_groups.new(name=name); g.add([i],val,'REPLACE')
def mesh(n,verts,faces,m,weights=None,col=bodycol):
    me=bpy.data.meshes.new(n); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(n,me); col.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    if weights: bind(o,weights)
    return o
def loft(n,rings,m,N=16,cap=True,sub=1):
    # ring=(centre,width vector,depth vector,radius width,radius depth,weights)
    verts=[]; weights=[]; faces=[]
    for c,u,v,a,b,w in rings:
        c,u,v=Vector(c),Vector(u),Vector(v)
        for k in range(N):
            ang=2*pi*k/N; verts.append(c+u*a*cos(ang)+v*b*sin(ang)); weights.append(w)
    for j in range(len(rings)-1):
        for k in range(N):
            a=j*N+k; b=j*N+(k+1)%N; faces.append((a,b,b+N,a+N))
    if cap: faces.extend([tuple(reversed(range(N))),tuple((len(rings)-1)*N+k for k in range(N))])
    o=mesh(n,verts,faces,m,weights)
    if sub:
        md=o.modifiers.new('Garment surface','SUBSURF'); md.levels=sub; md.render_levels=sub
    return o
def zrings(spec,w):
    return [((x,y,z),(1,0,0),(0,1,0),a,b,w(z)) for x,y,z,a,b in spec]
def cube(n,loc,scale,m,bn=None,bev=.008,col=bodycol):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n; move(o,col)
    o.scale=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
    if bev:
        md=o.modifiers.new('Soft manufactured edges','BEVEL'); md.width=bev; md.segments=3
        md=o.modifiers.new('Corner normals','WEIGHTED_NORMAL')
    if bn: bind(o,[{bn:1} for _ in o.data.vertices])
    return o
def tube(n,a,b,r,m,bn=None,col=bodycol):
    a,b=Vector(a),Vector(b); bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=(b-a).length,location=(a+b)/2)
    o=bpy.context.object; o.name=n; move(o,col); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(b-a).to_track_quat('Z','Y')
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(m)
    if bn: bind(o,[{bn:1} for _ in o.data.vertices])
    be=o.modifiers.new('Edge radius','BEVEL'); be.width=.002; be.segments=2
    for p in o.data.polygons:p.use_smooth=True
    return o
def torso_w(z):
    if z<1.08:return {'Hips':1}
    t=max(0,min(1,(z-1.12)/.24)); return {'Spine':1-t,'Chest':t}
loft('Jacket | shaped canvas shell',zrings([(0,0,1.0,.176,.118),(0,0,1.015,.183,.123),(0,0,1.06,.185,.123),(0,0,1.12,.176,.120),(0,0,1.23,.192,.133),(0,0,1.37,.223,.133),(0,0,1.45,.219,.118),(0,0,1.48,.188,.104),(0,0,1.51,.105,.084),(0,0,1.515,.083,.067)],torso_w),orange,24,False,2)
loft('Collar | open neck, no head',zrings([(0,0,1.49,.089,.073),(0,0,1.50,.087,.073),(0,0,1.548,.082,.068),(0,0,1.551,.082,.068)],lambda z:{'Chest':1}),navy,24,False,1)
loft('Collar lining',zrings([(0,0,1.49,.078,.063),(0,0,1.548,.075,.061)],lambda z:{'Chest':1}),dark,24,False,0)
loft('Trousers | pelvis',zrings([(0,0,.82,.151,.10),(0,0,.88,.18,.126),(0,0,.97,.175,.125),(0,0,1.02,.173,.117)],lambda z:{'Hips':1}),navy,24,True,2)
loft('Belt | continuous webbing',zrings([(0,0,.996,.188,.133),(0,0,1.0,.191,.135),(0,0,1.039,.19,.135),(0,0,1.042,.186,.132)],lambda z:{'Hips':1}),black,32,False,1)
cube('Belt buckle',(0,-.140,1.021),(.060,.013,.038),metal,'Hips',.006)
cube('Buckle inset',(0,-.148,1.021),(.038,.008,.021),dark,'Hips',.003)
for z in [1.07,1.13,1.19,1.25,1.31,1.37,1.43]:
    cube('Zipper placket',(0,-(.123 if z<1.2 else .135),z),(.016,.006,.062),navy,'Spine' if z<1.25 else 'Chest',.002)
cube('Zip pull',(0,-.145,1.40),(.012,.009,.025),metal,'Chest',.003)
for side,s in [('L',1),('R',-1)]:
    cube('Chest pocket.'+side,(s*.115,-.120,1.34),(.114,.031,.105),orange,'Chest',.012)
    cube('Pocket flap.'+side,(s*.115,-.144,1.379),(.117,.010,.029),navy,'Chest',.004)
    cube('Reflective chest strip.'+side,(s*.113,-.133,1.433),(.122,.007,.013),trim,'Chest',.002)
    cube('Belt keeper.'+side,(s*.13,-.108,1.02),(.02,.015,.061),orange,'Hips',.004)
    cube('Utility pouch.'+side,(s*.202,-.028,.944),(.065,.115,.132),navy,'Hips',.015)
    cube('Pouch flap.'+side,(s*.216,-.032,.998),(.055,.117,.022),black,'Hips',.005)
    tube('Tool loop.'+side,(s*.17,-.126,.996),(s*.20,-.126,.946),.009,black,'Hips')
    s,sh,el,wr,d,u,v=points[side]
    arm=[]
    for t,r in [(0,.084),(.07,.093),(.25,.086),(.55,.075),(.8,.068),(.93,.066),(1,.066),(1.07,.067),(1.2,.066),(1.45,.063),(1.7,.052),(1.92,.047),(2,.047)]:
        c=sh.lerp(el,t) if t<=1 else el.lerp(wr,t-1)
        tangent=(el-sh if t<1 else wr-el).normalized(); au=Vector((abs(tangent.z),0,-tangent.x)).normalized(); av=tangent.cross(au)
        blend=max(0,min(1,(t-.78)/.44)); w={'UpperArm.'+side:1-blend,'Forearm.'+side:blend}
        arm.append((c,au,av,r,r*.88,w))
    loft('Sleeve.'+side,arm,orange,16,True,2)
    for name,dist,length,rad,ma in [('Cuff',-.024,.044,.050,navy),('Wrist tape',-.058,.013,.052,trim),('Glove cuff',.005,.038,.045,dark)]:
        rs=[(wr+d*(dist+t),u,v,rad,rad*.70,{'Hand.'+side:1} if dist>=0 else {'Forearm.'+side:1}) for t in [-length/2,-length/2+.003,length/2-.003,length/2]]
        loft(name+'.'+side,rs,ma,16,True,1)
    rs=[(wr+d*t,u,v,a,b,{'Hand.'+side:1}) for t,a,b in [(.014,.035,.024),(.035,.041,.025),(.069,.043,.023),(.089,.041,.022),(.098,.037,.020)]]
    loft('Glove palm.'+side,rs,glove,16,True,2)
    for f in ['Index','Middle','Ring','Little','Thumb']:
        rs=[]
        for j in range(3):
            b=ad.bones[f'{f}{j+1}.{side}']; a=b.head_local; q=b.tail_local; td=(q-a).normalized()
            fu=Vector((abs(td.z),0,-td.x)).normalized(); fv=td.cross(fu)
            r=(.010 if f=='Little' else .0115) * (1-j*.12)
            for t in [0,.22,.78]:
                w={f'{f}{j+1}.{side}':1}
                if j>0 and t==0:w={f'{f}{j}.{side}':.5,f'{f}{j+1}.{side}':.5}
                rs.append((a.lerp(q,t),fu,fv,r*(1 if t!=.22 else 1.06),r*.88,w))
        rs.append((q,fu,fv,r*.5,r*.48,{f'{f}3.{side}':1}))
        loft('Glove '+f+'.'+side,rs,glove,10,True,1)
    # Dorsal glove reinforcement, follows the palm.
    patch=cube('Glove back reinforcement.'+side,wr+d*.058+Vector((0,.024,0)),(.057,.009,.047),dark,'Hand.'+side,.009)
    patch.rotation_euler[1]=s*-.43
    specs=[(s*.105,0,.97,.100,.110),(s*.108,0,.91,.109,.114),(s*.111,0,.83,.102,.106),(s*.113,-.006,.70,.093,.093),(s*.112,-.014,.58,.083,.081),(s*.112,-.018,.54,.082,.081),(s*.112,-.015,.50,.081,.077),(s*.113,-.003,.42,.077,.075),(s*.113,0,.29,.064,.066),(s*.113,0,.22,.061,.064),(s*.113,0,.205,.062,.066)]
    def legw(z):
        a=max(0,min(1,(z-.47)/.14)); return {'Thigh.'+side:a,'Shin.'+side:1-a}
    loft('Trouser leg.'+side,zrings(specs,legw),navy,16,True,2)
    cube('Knee reinforcement.'+side,(s*.112,-.083,.535),(.124,.023,.142),dark,'Shin.'+side,.026)
    cube('Cargo pocket.'+side,(s*.199,0,.757),(.031,.123,.144),navy,'Thigh.'+side,.011)
    cube('Cargo flap.'+side,(s*.216,-.002,.811),(.010,.126,.032),black,'Thigh.'+side,.005)
    loft('Boot upper.'+side,zrings([(s*.113,0,.065,.070,.083),(s*.113,0,.11,.072,.088),(s*.113,.005,.18,.073,.073),(s*.113,.008,.254,.069,.068),(s*.113,.008,.26,.067,.066)],lambda z:{'Foot.'+side:1}),dark,20,True,1)
    cube('Boot foot.'+side,(s*.113,-.073,.084),(.145,.30,.117),dark,'Foot.'+side,.043)
    cube('Boot sole.'+side,(s*.113,-.072,.029),(.151,.312,.040),black,'Foot.'+side,.018)
    cube('Toe cap.'+side,(s*.113,-.161,.094),(.147,.13,.085),navy,'Foot.'+side,.032)
    for yy in [-.198,-.15,-.10,-.05,0,.054]:
        cube('Sole tread.'+side,(s*.113,yy,.011),(.145,.020,.016),dark,'Foot.'+side,.003)
    for zz in [.13,.155,.18,.205]:
        tube('Boot lace.'+side,(s*.113-.031,-.067,zz),(s*.113+.031,-.068,zz+.009),.0028,black,'Foot.'+side)
    cube('Boot pull tab.'+side,(s*.113,.066,.244),(.026,.013,.054),navy,'Foot.'+side,.003)
# Small sewn badge, no decorative armour.
cube('Crew ID patch',(.11,-.148,1.344),(.072,.006,.027),label,'Chest',.002)
bpy.ops.object.text_add(location=(.079,-.152,1.337),rotation=(pi/2,0,0))
txt=bpy.context.object; txt.name='ODYSSEYUS embroidered label'; move(txt,bodycol); txt.data.body='ODYSSEYUS'; txt.data.size=.009; txt.data.extrude=.0001; txt.data.materials.append(navy)
bpy.ops.object.convert(target='MESH'); bind(txt,[{'Chest':1} for _ in txt.data.vertices])
# Normals outward and UVs for material replacement/export.
bpy.ops.object.select_all(action='DESELECT')
for o in bodycol.objects:
    if o.type=='MESH':o.select_set(True)
bpy.context.view_layer.objects.active=next(o for o in bodycol.objects if o.type=='MESH')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.uv.smart_project(island_margin=.02); bpy.ops.object.mode_set(mode='OBJECT')
# Sockets as named empties, bone-parented with an explicit local basis.
sockets={}
for bn in ['Socket_Waist','Socket_Hand.L','Socket_Hand.R','Socket_Belt.L','Socket_Belt.R']:
    o=bpy.data.objects.new(bn.replace('Socket_','ATTACH_'),None); rigcol.objects.link(o)
    o.empty_display_type='ARROWS'; o.empty_display_size=.055
    o.parent=rig; o.parent_type='BONE'; o.parent_bone=bn
    o.matrix_world=rig.matrix_world@ad.bones[bn].matrix_local
    sockets[bn]=o
# Independent arm IK controls + hand orientation; clavicles remain freely poseable.
for side in ['L','R']:
    pb=rig.pose.bones['Forearm.'+side]; ik=pb.constraints.new('IK'); ik.name='Two bone arm reach'; ik.target=rig; ik.subtarget='CTRL_Hand.'+side; ik.chain_count=2; ik.use_stretch=False
    # Pole-free solver preserves the rest elbow plane without a snapping pole singularity.
    pb.ik_stiffness_y=.6; pb.ik_stiffness_z=.25
    con=rig.pose.bones['Hand.'+side].constraints.new('COPY_ROTATION'); con.target=rig; con.subtarget='CTRL_Hand.'+side; con.target_space='WORLD'; con.owner_space='WORLD'
rig['asset']='Headless research-vessel crew | v01'
rig['scale_note']='metres; foot sole=0; eye reference=1.65; front=-Y'
rig['controls']='Move CTRL_Hand.L/R in Pose mode; rotate for grip orientation. Fingers are FK. Clavicle/Spine/Hips remain FK.'
rig['socket_axes']='ATTACH hand +Y = tool shaft; +Z = palm normal; origin at palm grip centre.'
rig['unity_rig']='Generic. No head/neck bones: do not auto-configure Humanoid.'
# Remove unused pole placeholders: the solver uses the rest elbow plane.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for side in ['L','R']:ad.edit_bones.remove(ad.edit_bones['CTRL_Elbow.'+side])
bpy.ops.object.mode_set(mode='OBJECT')
# Tool fit proxies, deliberately isolated from the character export.
def attach_proxy(o,sock):
    o.parent=sock; o.matrix_parent_inverse=Matrix.Identity(4)
hammer_sock=sockets['Socket_Hand.R']; chisel_sock=sockets['Socket_Hand.L']
o=tube('PROXY Hammer handle',(0,-.11,0),(0,.19,0),.015,black,col=testcol);attach_proxy(o,hammer_sock)
o=cube('PROXY Hammer steel head',(0,.18,0),(.20,.055,.052),metal,bev=.009,col=testcol);attach_proxy(o,hammer_sock)
o=tube('PROXY Chisel',(0,-.12,0),(0,.14,0),.014,metal,col=testcol);attach_proxy(o,chisel_sock)
o=tube('PROXY Chisel hand guard',(0,.045,0),(0,.055,0),.038,orange,col=testcol);attach_proxy(o,chisel_sock)
# Pose demonstration timeline. Controls are keyframed, deform chain stays editable.
rig.animation_data_create()
def control(side,pos,grip=False):
    pb=rig.pose.bones['CTRL_Hand.'+side]
    if grip:
        # hand local Y points forward; local X points up: tool shaft stands upright.
        y=Vector((0,-1,0)); x=Vector((0,0,1 if side=='R' else -1)); z=x.cross(y)
        rot=Matrix((x,y,z)).transposed().to_4x4(); rot.translation=Vector(pos); pb.matrix=rot
    else:pb.matrix=Matrix.Translation(Vector(pos)-ad.bones[pb.name].head_local)@ad.bones[pb.name].matrix_local
    pb.keyframe_insert('location');pb.keyframe_insert('rotation_quaternion');pb.keyframe_insert('scale')
def fingers(side,curl):
    for f in ['Index','Middle','Ring','Little','Thumb']:
        for j in range(1,4):
            pb=rig.pose.bones[f'{f}{j}.{side}'];pb.rotation_mode='XYZ'
            # Bone local X is lateral; sign was checked against both hand rest bases.
            pb.rotation_euler=(curl*(.72 if j==1 else 1.0)*(-1 if side=='L' else 1),0,0)
            if f=='Thumb':pb.rotation_euler[0]*=.55
            pb.keyframe_insert('rotation_euler')
poses=[(1,'01 REST',None,None,0),(25,'02 SINGLE TOOL',(-.23,-.34,1.22),None,1.05),(50,'03 REACH RIGHT BELT',(-.235,-.10,1.04),None,.4),(70,'04 REACH LEFT BELT',None,(.235,-.10,1.04),.4),(95,'05 HAMMER AND CHISEL',(-.23,-.34,1.24),(.19,-.38,1.13),1.05),(115,'06 HAMMER RAISED',(-.26,-.26,1.40),(.19,-.38,1.13),1.05),(135,'07 CONTROLLED STRIKE',(-.16,-.40,1.24),(.19,-.38,1.13),1.05)]
for frame,name,r,l,c in poses:
    sc.frame_set(frame)
    for side,pos in [('R',r),('L',l)]:
        control(side,pos if pos else points[side][3],pos is not None)
        fingers(side,c if pos else 0)
    sc.timeline_markers.new(name,frame=frame)
if rig.animation_data.action:rig.animation_data.action.name='Crew | Grip and belt reach demonstration';rig.animation_data.action.use_fake_user=True
sc.frame_start=1;sc.frame_end=135;sc.render.fps=30
# Studio and matching first-person cameras.
floor=mat('Studio deck',(.055,.079,.10),.88)
cube('Studio floor',(0,0,-.033),(200,200,.04),floor,col=studio,bev=0)
def camera(n,loc,target,lens=52,ortho=None):
    d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);studio.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.05
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    return o
hero=camera('CAM | Crew three quarter', (2.45,-4.5,2.55),(0,0,.83),ortho=1.95)
front=camera('CAM | Front',(0,-4,1.05),(0,0,.82),ortho=1.9)
fps=camera('CAM | First person tools',(0,0,1.65),(0,-1.0,1.13));fps.data.lens_unit='FOV';fps.data.sensor_fit='VERTICAL';fps.data.angle=math.radians(75)
down=camera('CAM | First person look down',(0,0,1.65),(0,-.19,.45));down.data.lens_unit='FOV';down.data.sensor_fit='VERTICAL';down.data.angle=math.radians(75)
for n,loc,power,size,color in [('Key',(-3,-4,5),650,4,(1,.84,.68)),('Fill',(3,-2,3),450,3,(.63,.80,1)),('Rim',(0,3,4),850,3,(.72,.88,1))]:
    d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(n,d);studio.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
sc.camera=hero;sc.frame_set(1);testcol.hide_render=True
for o in testcol.objects:o.hide_set(True)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_distance=2.6;a.spaces.active.region_3d.view_location=(0,0,.85)
        a.spaces.active.region_3d.view_rotation=hero.rotation_euler.to_quaternion();a.spaces.active.shading.type='MATERIAL'
        a.spaces.active.overlay.show_floor=False
sc.render.image_settings.file_format='PNG'
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/Odysseyus_Crew_Body_v01.blend')
result={'file':bpy.data.filepath,'mesh_objects':len(bodycol.objects),'bones':len(ad.bones),'frames':[(a,b) for a,b,*_ in poses]}
