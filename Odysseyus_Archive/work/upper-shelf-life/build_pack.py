import bpy, math, random, json, os, bmesh
import numpy as np
from mathutils import Vector
from pathlib import Path
OUT=Path(r'C:/Users/emira/Documents/ChatGPT/Odysseyus/work/upper-shelf-life')
assert len(bpy.context.scene.objects)==0, 'Build only in the inspected empty scene'
scene=bpy.context.scene; scene.name='Upper Shelf Life - Asset Studio'
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
assets=bpy.data.collections.new('UPPER_SHELF_LIFE');scene.collection.children.link(assets)
studio=bpy.data.collections.new('STUDIO_preview_only');scene.collection.children.link(studio)
families=[]
for name in ['01_Cup_Sponges','02_Branch_Colonies','03_Encrusting_Colonies','04_Short_Algae']:
    c=bpy.data.collections.new(name);assets.children.link(c);families.append(c)

def material(name,color,seed):
    rng=np.random.default_rng(seed);n=512
    y,x=np.mgrid[0:n,0:n]/n
    broad=(np.sin(x*math.tau*3+np.sin(y*math.tau*2))+np.sin(y*math.tau*5+x*math.tau*2))*.09
    grain=rng.random((n,n))*.12
    pores=np.zeros((n,n))
    for k in range(240):
        px,py=rng.random(2);radius=rng.uniform(.0015,.006)
        dx=np.minimum(abs(x-px),1-abs(x-px));dy=np.minimum(abs(y-py),1-abs(y-py))
        pores=np.maximum(pores,np.exp(-(dx*dx+dy*dy)/(radius*radius)))
    texture=np.ones((n,n,4),dtype=np.float32)
    for i,c in enumerate(color):texture[:,:,i]=np.clip(c*(.9+broad+grain-pores*.24),0,1)
    im=bpy.data.images.new(name+'_BaseColor',width=n,height=n,alpha=False)
    im.pixels.foreach_set(texture.ravel());im.filepath_raw=str(OUT/'textures'/f'{name}_BaseColor.png');im.file_format='PNG';im.save();im.pack()
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nodes=m.node_tree.nodes;bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.72
    tex=nodes.new('ShaderNodeTexImage');tex.image=im;m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    return m
mats=[material('Sponge_PaleOchre',(.56,.43,.24),1),material('Branch_Bone',(.61,.59,.46),2),material('Crust_DustyRose',(.37,.17,.23),3),material('Algae_OliveBurgundy',(.23,.28,.12),4)]

def mesh_object(name,vertices,faces,col,mat):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj);mesh.materials.append(mat)
    for p in mesh.polygons:p.use_smooth=True
    # Unwrap each face through its dominant plane; stable UVs, no shader-only texture dependency.
    uv=mesh.uv_layers.new(name='UVMap')
    for p in mesh.polygons:
        axis=max(range(3),key=lambda a:abs(p.normal[a]));axes=[a for a in range(3) if a!=axis]
        for li in p.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(v[axes[0]]*1.7,v[axes[1]]*1.7)
    obj['family']=col.name;obj['origin']='base centre, metres';obj['scope']='Upper shelf cold-water inspired; not species reconstruction'
    obj.asset_mark();return obj

def tube(v,f,path,radii,sides=8):
    start=len(v)
    for j,point in enumerate(path):
        tangent=Vector(path[min(j+1,len(path)-1)])-Vector(path[max(0,j-1)])
        tangent.normalize();ref=Vector((0,0,1)) if abs(tangent.z)<.9 else Vector((1,0,0))
        u=tangent.cross(ref).normalized();w=tangent.cross(u).normalized()
        for k in range(sides):
            a=k*math.tau/sides;v.append(tuple(Vector(point)+radii[j]*(math.cos(a)*u+math.sin(a)*w)))
    for j in range(len(path)-1):
        for k in range(sides):
            a=start+j*sides+k;b=start+j*sides+(k+1)%sides;f.append((a,b,b+sides,a+sides))
    f.append(tuple(start+k for k in reversed(range(sides))))
    end=start+(len(path)-1)*sides;f.append(tuple(end+k for k in range(sides)))

def cups(seed):
    r=random.Random(seed);v=[];f=[]
    count=seed%3+2
    for c in range(count):
        angle=c*2.4;offset=Vector((math.cos(angle)*.18*c,math.sin(angle)*.14*c,0))
        h=r.uniform(.22,.49);rad=r.uniform(.12,.21);sides=40;start=len(v)
        # Closed vessel profile: outer base to irregular lip, down inner wall to bowl floor.
        profile=[(.30,0),(.52,.10),(.78,.30),(.95,.58),(1,.84),(1.02,1),(.84,.98),(.82,.79),(.73,.55),(.50,.29),(.20,.23)]
        for j,(rr,z) in enumerate(profile):
            for k in range(sides):
                a=k*math.tau/sides;w=1+.055*math.sin(a*5+seed)+.025*math.sin(a*9+c)
                zz=h*z+(h*.045*math.sin(a*3+seed)*z)
                v.append(tuple(offset+Vector((rad*rr*w*math.cos(a)+zz*.18,rad*rr*w*math.sin(a),zz))))
        for j in range(len(profile)-1):
            for k in range(sides):
                a=start+j*sides+k;b=start+j*sides+(k+1)%sides;f.append((a,b,b+sides,a+sides))
        f.append(tuple(start+k for k in reversed(range(sides))));end=start+(len(profile)-1)*sides;f.append(tuple(end+k for k in range(sides)))
    return v,f

def branches(seed):
    r=random.Random(seed);v=[];f=[]
    for stalk in range(3+seed%3):
        a=stalk*2.4;base=Vector((math.cos(a)*.12,math.sin(a)*.12,.018));height=r.uniform(.32,.7)
        bend=Vector((r.uniform(-.16,.16),r.uniform(-.12,.12),height))
        path=[base+bend*(j/8)+Vector((.024*math.sin(j*.7+stalk),0,0)) for j in range(9)]
        tube(v,f,path,[.019*(1-j/10) for j in range(9)])
        for j in range(2,8):
            origin=path[j];a=r.uniform(0,math.tau);length=r.uniform(.10,.24)*(1-j*.065)
            delta=Vector((math.cos(a)*length,math.sin(a)*length,length*.7))
            bp=[origin+delta*(k/4)+Vector((0,0,.015*math.sin(k))) for k in range(5)]
            tube(v,f,bp,[.011,.009,.006,.004,.0018],7)
            for k in [2,3]:
                q=bp[k];side=Vector((-delta.y,delta.x,delta.z*.35))*.48
                tube(v,f,[q,q+side*.5,q+side],[.005,.003,.0012],6)
    return v,f

def crust(seed):
    r=random.Random(seed);v=[];f=[]
    for patch in range(5+seed%3):
        cx=r.uniform(-.32,.32);cy=r.uniform(-.26,.26);radius=r.uniform(.13,.25);n=36;start=len(v)
        # Low lobed, closed shells, intended to overlap or sit slightly embedded in rock.
        for j in range(5):
            t=j/4;rr=.015+(1-t)*radius
            for k in range(n):
                a=k*math.tau/n;lobes=1+.14*math.sin(a*5+patch)+.10*math.sin(a*3+seed)
                v.append((cx+rr*lobes*math.cos(a),cy+rr*lobes*math.sin(a),.014+patch*.002+.055*math.sin(t*math.pi/2)+.008*math.sin(a*6)*t))
        for j in range(4):
            for k in range(n):
                a=start+j*n+k;b=start+j*n+(k+1)%n;f.append((a,b,b+n,a+n))
        f.append(tuple(start+k for k in reversed(range(n))));end=start+4*n;f.append(tuple(end+k for k in range(n)))
    return v,f

def algae(seed):
    r=random.Random(seed);v=[];f=[]
    for leaf in range(7+seed%4):
        angle=r.uniform(0,math.tau);length=r.uniform(.28,.65);width=r.uniform(.035,.075);bend=r.uniform(.10,.27)
        base=Vector((r.uniform(-.065,.065),r.uniform(-.065,.065),.012));start=len(v);steps=16
        for j in range(steps+1):
            t=j/steps;mid=base+Vector((math.cos(angle)*bend*t*t,math.sin(angle)*bend*t*t,length*t-.09*t*t))
            w=width*(.12+.88*math.sin(math.pi*t)**.65);side=Vector((-math.sin(angle+t*.8),math.cos(angle+t*.8),0))
            for k in [-1,0,1]:v.append(tuple(mid+side*w*k+Vector((0,0,abs(k)*.012*math.sin(t*24+leaf)))))
        for j in range(steps):
            for k in range(2):a=start+j*3+k;f.append((a,a+1,a+4,a+3))
    return v,f

objects=[];manifest=[]
for family,(fn,col,mat) in enumerate(zip([cups,branches,crust,algae],families,mats)):
    for variant in range(3):
        seed=310+family*40+variant*13;v,f=fn(seed)
        obj=mesh_object(f'USL_{["CupSponge","BranchColony","CrustColony","ShortAlgae"][family]}_{variant+1:02}',v,f,col,mat)
        bpy.context.view_layer.objects.active=obj;obj.select_set(True)
        if family==3:
            mod=obj.modifiers.new('Leaf thickness','SOLIDIFY');mod.thickness=.002;mod.use_rim=True;bpy.ops.object.modifier_apply(modifier=mod.name)
        # Normalize only the pivot; retain authored variation and true dimensions.
        bottom=min(p.co.z for p in obj.data.vertices)
        for p in obj.data.vertices:p.co.z-=bottom
        obj['seed']=seed;obj.location=((family-1.5)*1.65,(variant-1)*1.5,0);objects.append(obj);obj.select_set(False)
        obj.data.calc_loop_triangles();manifest.append({'name':obj.name,'seed':seed,'triangles':len(obj.data.loop_triangles)})

def flatmat(name,color,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.7;bs.inputs['Metallic'].default_value=metal;return m
slate=flatmat('Studio slate',(.025,.044,.050));letter=flatmat('Studio typography',(.53,.69,.68));floor=flatmat('Studio background',(.012,.021,.026))
def studio_move(obj):
    for c in list(obj.users_collection):c.objects.unlink(obj)
    studio.objects.link(obj)
def label(body,loc,size=.09):
    curve=bpy.data.curves.new('Label','FONT');curve.body=body;curve.size=size;curve.align_x='CENTER';curve.extrude=.0002
    o=bpy.data.objects.new(body,curve);studio.objects.link(o);o.location=loc;curve.materials.append(letter)
for i,obj in enumerate(objects):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.62,depth=.045,location=(obj.location.x,obj.location.y,-.033))
    base=bpy.context.object;studio_move(base);base.name='Display only - '+obj.name;base.data.materials.append(slate)
    bevel=base.modifiers.new('Soft edge','BEVEL');bevel.width=.015;bevel.segments=2
    label(f'{i//3+1:02} / {i%3+1:02}',(obj.location.x,obj.location.y-.76,-.014),.075)
for i,name in enumerate(['CUP SPONGES','BRANCH COLONIES','ENCRUSTING FORMS','SHORT ALGAE']):label(name,((i-1.5)*1.65,-2.65,-.02),.105)
label('ODYSSEYUS   /   UPPER SHELF LIFE', (0,2.6,0),.24)
label('COLD WATER STUDY     -     12 VARIANTS     -     METRIC ASSETS',(0,2.29,0),.095)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.06));studio_move(bpy.context.object);bpy.context.object.data.materials.append(floor)
world=bpy.data.worlds.new('Studio world');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.17,.24,.28,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
def point_at(obj,p):obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
for name,loc,power,size,color in [('Key',(-3,-4,7),1000,7,(.8,.9,1)),('Warm rim',(4,3,5),900,5,(1,.82,.64)),('Fill',(-4,4,3),550,4,(.5,.75,1))]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    o=bpy.data.objects.new(name,data);studio.objects.link(o);o.location=loc;point_at(o,(0,0,0))
camera=bpy.data.objects.new('Pack Overview',bpy.data.cameras.new('Pack Overview'));studio.objects.link(camera);camera.location=(3,-7,9);point_at(camera,(0,0,0));camera.data.type='ORTHO';camera.data.ortho_scale=8.8;scene.camera=camera
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1300;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
bpy.ops.object.select_all(action='DESELECT')
for obj in objects:
    old=obj.location.copy();obj.location=(0,0,0);obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(OUT/'exports'/f'{obj.name}.fbx'),use_selection=True,object_types={'MESH'},bake_anim=False,add_leaf_bones=False,path_mode='COPY',embed_textures=True,axis_forward='-Z',axis_up='Y',use_triangles=True)
    obj.location=old;obj.select_set(False)
bpy.context.view_layer.update()
for row,obj in zip(manifest,objects):row['dimensions_m']=[round(x,3) for x in obj.dimensions]
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
source=bpy.data.texts.new('build_pack.py');source.write(Path(__file__).read_text())
scene.render.filepath=str(OUT/'UpperShelfLife_Overview.png')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Odysseyus_UpperShelfLife_v01.blend'))
result={'blend':bpy.data.filepath,'assets':manifest,'textures':4}
