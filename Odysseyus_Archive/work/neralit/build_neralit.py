"""Run with Blender --background --factory-startup --python this_file.
Creates a standalone, reproducible Neralit morphology study.
"""
import bpy, bmesh, math, random, json
from pathlib import Path
from mathutils import Vector
from mathutils.noise import noise_vector

OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'previews').mkdir(exist_ok=True)
assert not bpy.data.filepath, 'Run in a fresh background process only.'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.name = 'Odysseyus - Neralit Morphology Study'
scene.unit_settings.system = 'METRIC'
assets = bpy.data.collections.new('NERALIT - six formations')
scene.collection.children.link(assets)
studio = bpy.data.collections.new('STUDIO - presentation only')
scene.collection.children.link(studio)
rng = random.Random(914)

def material(name, color, rough=.4, metallic=.0, rock=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    n = m.node_tree.nodes; links = m.node_tree.links
    bs = n.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metallic
    bs.inputs['Coat Weight'].default_value = .12 if not rock else .0
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 7 if rock else 28
    noise.inputs['Detail'].default_value = 4
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .18
    ramp.color_ramp.elements[0].color = (*(c*.48 for c in color),1)
    ramp.color_ramp.elements[1].position = .83
    ramp.color_ramp.elements[1].color = (*(min(c*1.3,1) for c in color),1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]); links.new(ramp.outputs[0],bs.inputs['Base Color'])
    fine = n.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 110 if rock else 180
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .48 if rock else .13
    bump.inputs['Distance'].default_value = .032 if rock else .003
    links.new(fine.outputs['Fac'],bump.inputs['Height']); links.new(bump.outputs[0],bs.inputs['Normal'])
    return m

crystal = [material('Neralit - steel blue',(.19,.32,.40),.24,.27),
           material('Neralit - pale fracture',(.38,.50,.55),.31,.20),
           material('Neralit - deep slate',(.095,.18,.23),.29,.30)]
basalt = material('Host rock - weathered basalt',(.105,.115,.12),.92,rock=True)
ochre = material('Alteration - iron brown',(.24,.15,.08),.83,rock=True)
crust = material('Manganese - dark crust',(.052,.047,.043),.90,rock=True)
floor_mat = material('Studio - ink',(.018,.026,.035),.8)
plinth_mat = material('Specimen tray - graphite',(.042,.059,.072),.61,.15)
type_mat = material('Typography - frost',(.6,.75,.79),.7)
for mat in [floor_mat,plinth_mat,type_mat]:
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Coat Weight'].default_value=0
    bs.inputs['Specular IOR Level'].default_value=.15
    for socket in ['Base Color','Normal']:
        for link in list(bs.inputs[socket].links):mat.node_tree.links.remove(link)

def mesh(name, v, f, mat, col):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob); me.materials.append(mat)
    return ob

def shard(col, origin, direction, length, radius, aspect=1, sides=6):
    q=Vector(direction).normalized().to_track_quat('Z','Y')
    phase=rng.random()*math.tau
    v=[]
    # Unequal widths and off-axis terminations avoid identical perfect pencils.
    widths=[rng.uniform(.82,1.13) for _ in range(sides)]
    for z,s,shift in [(0,.82,0),(length*.72,1,.04*radius),(length,.32,.20*radius)]:
        for k in range(sides):
            a=phase+k*math.tau/sides
            p=Vector((math.cos(a)*radius*s*widths[k]+shift,math.sin(a)*radius*aspect*s*widths[k],z))
            v.append(tuple(Vector(origin)+q@p))
    f=[tuple(reversed(range(sides)))]
    for j in range(2):
        for k in range(sides):
            a=j*sides+k; b=j*sides+(k+1)%sides
            f.append((a,b,b+sides,a+sides))
    f.append(tuple(range(2*sides,3*sides)))
    ob=mesh('Neralit crystal',v,f,crystal[0],col)
    ob.data.materials.append(crystal[1]); ob.data.materials.append(crystal[2])
    for p in ob.data.polygons:
        p.material_index=rng.choices([0,1,2],[6,2,2])[0]
    return ob

def stone(col,center,scale,mat=basalt,sub=2):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    for v in bm.verts:
        factor=rng.uniform(.88,1.13)
        v.co=Vector((v.co.x*scale[0],v.co.y*scale[1],v.co.z*scale[2]))*factor+Vector(center)
    me=bpy.data.meshes.new('Geological matrix'); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new('Host matrix',me);col.objects.link(ob);me.materials.append(mat)
    return ob

def make_family(index, title, subtitle, position):
    col=bpy.data.collections.new(f'{index:02d}_{title}'); assets.children.link(col)
    return col

specs=[('Prismatic_Cluster','PRISMATIC CLUSTER','01 / exposed crystal growth',(-3.25,1.8)),
       ('Tabular_Fan','TABULAR FAN','02 / compressed plate habit',(0,1.8)),
       ('Hydrothermal_Vein','VEIN IN HOST ROCK','03 / fracture-bound mineral',(3.25,1.8)),
       ('Crystal_Vug','CRYSTAL VUG','04 / inward cavity growth',(-3.25,-1.8)),
       ('Weathered_Nodules','WEATHERED NODULES','05 / sediment-worn fragments',(0,-1.8)),
       ('Branching_Aggregate','BRANCHING AGGREGATE','06 / irregular intergrowth',(3.25,-1.8))]
models=[]
for idx,(name,title,subtitle,pos) in enumerate(specs,1):
    col=make_family(idx,name,subtitle,pos)
    if idx==1:
        stone(col,(0,0,.15),(.77,.59,.24))
        for j in range(17):
            a=rng.random()*math.tau; d=rng.uniform(.05,.59)
            shard(col,(math.cos(a)*d,math.sin(a)*d,.18),
                  (math.cos(a)*d*.7,math.sin(a)*d*.7,1),rng.uniform(.48,1.4)*(1-d*.35),rng.uniform(.10,.18))
        for j in range(14):
            a=rng.random()*math.tau
            stone(col,(.58*math.cos(a),.43*math.sin(a),.19),(.11,.08,.075),ochre,1)
    elif idx==2:
        stone(col,(0,.06,.12),(.65,.4,.20))
        for j in range(11):
            angle=(j-5)*.17
            shard(col,(rng.uniform(-.17,.17),rng.uniform(-.14,.14),.12),
                  (math.sin(angle),rng.uniform(-.18,.18),math.cos(angle)),rng.uniform(.85,1.45),rng.uniform(.20,.32),.19,6)
    elif idx==3:
        # Two jagged shoulders expose a mineral seam, instead of floating stripes.
        stone(col,(-.42,0,.29),(.50,.79,.42),sub=3)
        stone(col,(.44,.03,.29),(.46,.78,.40),sub=3)
        for j in range(29):
            y=-.70+j*.05; x=.06*math.sin(y*9)
            shard(col,(x,y,.28),(rng.uniform(-.4,.4),rng.uniform(-.25,.25),1),rng.uniform(.20,.36),rng.uniform(.075,.115),.8)
        for j in range(20):
            y=rng.uniform(-.7,.7)
            stone(col,((-.19 if j%2 else .21)+.045*math.sin(y*9),y,.43),(.07,.11,.065),ochre,1)
    elif idx==4:
        # Closed irregular annular host with a bottom; cavity points towards camera.
        n=36; v=[]
        profiles=[(.78,.06),(.95,.30),(.81,.63),(.59,.62),(.49,.26),(.30,.13)]
        jitter=[rng.uniform(.91,1.09) for _ in range(n)]
        for r,z in profiles:
            for k in range(n):
                a=k*math.tau/n
                v.append((r*math.cos(a)*jitter[k],r*.86*math.sin(a)*jitter[k],z+(rng.uniform(-.06,.06) if z>.2 else 0)))
        f=[]
        for j in range(len(profiles)-1):
            for k in range(n):
                a=j*n+k;b=j*n+(k+1)%n
                f.extend([(a,b,b+n),(a,b+n,a+n)])
        f.extend([tuple(reversed(range(n))),tuple(range(5*n,6*n))])
        mesh('Open mineral cavity',v,f,basalt,col)
        for j in range(65):
            a=rng.random()*math.tau; r=rng.uniform(.38,.62)
            shard(col,(r*math.cos(a),r*.86*math.sin(a),rng.uniform(.22,.51)),
                  (-.65*math.cos(a),-.65*math.sin(a),rng.uniform(.6,1)),rng.uniform(.12,.28),rng.uniform(.045,.09))
        for j in range(20):
            a=rng.random()*math.tau;r=rng.uniform(0,.36)
            shard(col,(r*math.cos(a),r*math.sin(a),.14),(0,0,1),rng.uniform(.12,.24),.07)
    elif idx==5:
        for c,s in [((-.37,.20,.26),(.49,.40,.29)),((.37,.18,.21),(.37,.32,.24)),((.02,-.40,.16),(.30,.23,.19))]:
            ob=stone(col,c,s,crystal[0],3)
            ob.data.materials.append(crust);ob.data.materials.append(basalt);ob.data.materials.append(crystal[1])
            for p in ob.data.polygons:
                center=sum((ob.data.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
                patch=noise_vector(center*4.5).x
                p.material_index=1 if patch<-.05 else (2 if patch<.13 else 0)
            # Partly buried fresh cleavage visible through worn rind.
            for j in range(4):
                shard(col,(c[0]+rng.uniform(-.17,.17),c[1]+rng.uniform(-.12,.12),c[2]+s[2]*.65),
                      (rng.uniform(-.3,.3),0,1),rng.uniform(.10,.19),.11,.65)
    else:
        stone(col,(0,0,.13),(.57,.44,.19),crust)
        shard(col,(0,0,.12),(.03,0,1),1.2,.18)
        for side in [-1,1]:
            for k in range(4):
                z=.30+k*.22; endx=side*(.56-k*.065)
                direction=Vector((endx,(-1)**k*.15,.30))
                shard(col,(0,0,z),direction,direction.length,.11-k*.009)
                end=Vector((0,0,z))+direction*.85
                for j in [-1,1]:
                    shard(col,end,(side*.18,j*.20,.75),rng.uniform(.24,.42),.06)
        for j in range(8):
            a=j*math.tau/8
            shard(col,(.25*math.cos(a),.25*math.sin(a),.14),(.3*math.cos(a),.3*math.sin(a),1),rng.uniform(.2,.45),.075)
    # One named mesh per variant, separate material slots retained.
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=list(col.objects)[0]
    bpy.ops.object.join(); ob=bpy.context.object;ob.name=f'NER_{idx:02d}_{name}'
    # All component vertices were authored relative to a base-centred origin.
    minz=min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices: v.co.z-=minz
    uv=ob.data.uv_layers.new(name='UVMap')
    for p in ob.data.polygons:
        axis=max(range(3),key=lambda a:abs(p.normal[a]));axes=[a for a in range(3) if a!=axis]
        for li in p.loop_indices:
            co=ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]],co[axes[1]])
    ob.location=(pos[0],pos[1],.13)
    ob['formation']=title; ob['description']=subtitle
    ob['design_note']='Fictional grey-blue hydrothermal mineral. Morphology does not determine purity.'
    ob['uv_note']='Planar tile coordinates; not an atlas or lightmap unwrap.'
    ob.asset_mark(); ob.asset_data.description=title+' | Odysseyus Neralit morphology study'
    models.append(ob)

def move_to_studio(ob):
    for c in list(ob.users_collection):c.objects.unlink(ob)
    studio.objects.link(ob)

def text_obj(body,loc,size,mat):
    cu=bpy.data.curves.new(body,'FONT');cu.body=body;cu.size=size;cu.align_x='CENTER';cu.extrude=0
    ob=bpy.data.objects.new(body,cu);studio.objects.link(ob);ob.location=loc;cu.materials.append(mat)
    return ob

for name,title,subtitle,pos in specs:
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=1.22,depth=.12,location=(*pos,.04))
    ob=bpy.context.object;ob.name='Tray - '+title;ob.data.materials.append(plinth_mat);move_to_studio(ob)
    bevel=ob.modifiers.new('Soft tray edge','BEVEL');bevel.width=.025;bevel.segments=3
    text_obj(title,(pos[0],pos[1]-1.40,.016),.155,type_mat)
    text_obj(subtitle,(pos[0],pos[1]-1.65,.016),.096,type_mat)
text_obj('N E R A L I T', (0,4.05,.016),.48,type_mat)
text_obj('ODYSSEYUS   /   MINERAL MORPHOLOGY STUDIES   /   01', (0,3.68,.016),.12,type_mat)
text_obj('GREY-BLUE HYDROTHERMAL MINERAL     -     SIX FORMATIONS', (0,-4.08,.016),.13,type_mat)
bpy.ops.mesh.primitive_plane_add(size=200)
ob=bpy.context.object;ob.name='Studio backdrop';ob.location.z=-.04;ob.data.materials.append(floor_mat);move_to_studio(ob)

def aim(ob,point): ob.rotation_euler=(Vector(point)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    ob=bpy.data.objects.new(name,data);studio.objects.link(ob);ob.location=loc;aim(ob,(0,0,0))
light('Large soft key',(-3,-4,9),2100,7,(.80,.90,1))
light('Warm geological fill',(5,0,6),1550,5,(1,.86,.69))
light('Cold edge light',(-1,6,7),2400,5,(.63,.81,1))
cam=bpy.data.cameras.new('Comparison Camera');ob=bpy.data.objects.new('Comparison Camera',cam);studio.objects.link(ob)
ob.location=(0,-10.5,17.5);aim(ob,(0,.05,0));cam.type='ORTHO';cam.ortho_scale=11.9;scene.camera=ob
scene.world.color=(.15,.15,.15)
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1450;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
for ob in models:ob.select_set(True)
bpy.context.view_layer.objects.active=models[0]
bpy.context.view_layer.update()
report=[]
for ob in models:
    bm=bmesh.new();bm.from_mesh(ob.data)
    report.append({'name':ob.name,'vertices':len(ob.data.vertices),'triangles':sum(len(p.vertices)-2 for p in ob.data.polygons),
                   'dimensions_m':list(ob.dimensions),'boundary_edges':sum(e.is_boundary for e in bm.edges),
                   'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)})
    bm.free()
(OUT/'model_inventory.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
scene.render.filepath=str(OUT/'previews'/'Neralit_Six_Formations.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Odysseyus_Neralit_Study_v01.blend'))
bpy.ops.render.render(write_still=True)
print('NERALIT_BUILD_COMPLETE',json.dumps(report))
