import bpy, math, random, json, bmesh
from mathutils import Vector
from pathlib import Path
base=Path(r'C:/Users/emira/Documents/ChatGPT/Odysseyus/work/upper-shelf-life')
out=base/'revision_v02';out.mkdir(exist_ok=True);(out/'exports').mkdir(exist_ok=True)
assert bpy.data.filepath.endswith('Odysseyus_UpperShelfLife_v01.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'BeforeCrustRefinement.blend'),copy=True)
if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
edge=bpy.data.materials.new('Crust pale growth edge');edge.diffuse_color=(.40,.23,.29,1);edge.use_nodes=True
edge.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=edge.diffuse_color
edge.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.82
for index in range(3):
    obj=bpy.data.objects[f'USL_CrustColony_{index+1:02}'];old=obj.data
    n=120;rings=10;seed=903+index*31;rand=random.Random(seed);ph=[rand.random()*math.tau for k in range(6)]
    v=[(0,0,.004)];f=[]
    for j in range(1,rings+1):
        t=.975 if j==9 else j/rings
        for k in range(n):
            a=k*math.tau/n
            radius=.43*(1+.19*math.sin(a*2+ph[0])+.13*math.sin(a*3+ph[1])+.075*math.sin(a*7+ph[2])+.035*math.sin(a*17+ph[3])+.017*math.sin(a*31+ph[4]))
            x=math.cos(a)*radius*t;y=math.sin(a)*radius*t*(.82+index*.06)
            z=.004+.0013*math.sin(x*31+seed)*math.sin(y*24)+.0008*math.sin(x*72+y*39)
            v.append((x,y,z))
    for k in range(n):f.append((0,1+k,1+(k+1)%n))
    for j in range(rings-1):
        for k in range(n):
            a=1+j*n+k;b=1+j*n+(k+1)%n;f.append((a,a+n,b+n,b))
    mesh=bpy.data.meshes.new(obj.name+'_ThinCrust');mesh.from_pydata(v,[],f);mesh.update();obj.data=mesh
    mesh.materials.append(old.materials[0]);mesh.materials.append(edge)
    uv=mesh.uv_layers.new(name='UVMap')
    for p in mesh.polygons:
        p.use_smooth=True
        if p.index>=len(mesh.polygons)-n:p.material_index=1
        for li in p.loop_indices:
            co=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(co.x*1.7,co.y*1.7)
    mod=obj.modifiers.new('Thin mineral crust - 2mm','SOLIDIFY');mod.thickness=.002;mod.offset=-1
    obj['placement']='Add Shrinkwrap above Solidify, target rock, positive surface offset 0.003m. FBX is a flat static patch.'
    obj['seed']=seed

# A separate placement study demonstrates actual conformation to a curved rock.
col=bpy.data.collections.new('CRUST_PLACEMENT_STUDY_preview_only');bpy.context.scene.collection.children.link(col)
def move(obj):
    for c in list(obj.users_collection):c.objects.unlink(obj)
    col.objects.link(obj)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(0,-4.5,.28));rock=bpy.context.object;move(rock);rock.name='Placement study rock - not exported'
for vert in rock.data.vertices:
    p=vert.co;fac=1+.06*math.sin(p.x*7+p.y*4)*math.cos(p.z*8);p.x*=1.1*fac;p.y*=.75*fac;p.z*=.5*fac
rock.data.materials.append(bpy.data.materials['Studio slate'])
for p in rock.data.polygons:p.use_smooth=True
for i in range(3):
    src=bpy.data.objects[f'USL_CrustColony_{i+1:02}']
    flat=src.copy();flat.data=src.data;col.objects.link(flat);flat.name=f'Flat patch example {i+1}';flat.location=((i-1)*1.15,-6.15,0)
    applied=src.copy();applied.data=src.data;col.objects.link(applied);applied.name=f'Rock conforming example {i+1}';applied.location=((i-1)*.62,-4.5+(.27 if i==1 else 0),1.4);applied.scale=(.5,.5,.5)
    shrink=applied.modifiers.new('Conform to rock','SHRINKWRAP');shrink.target=rock;shrink.wrap_method='PROJECT';shrink.use_project_z=True;shrink.use_negative_direction=True;shrink.use_positive_direction=False;shrink.offset=.012
    bpy.context.view_layer.objects.active=applied;bpy.ops.object.modifier_move_up(modifier=shrink.name)
def label(text,loc,size):
    c=bpy.data.curves.new(text,'FONT');c.body=text;c.size=size;c.align_x='CENTER';c.materials.append(bpy.data.materials['Studio typography'])
    o=bpy.data.objects.new(text,c);col.objects.link(o);o.location=loc
label('THIN ENCRUSTING COLONIES',(0,-3.4,0),.17)
label('ROCK-CONFORMING PLACEMENT',(0,-5.4,0),.085)
label('THREE FLAT ASSET VARIANTS  /  2 mm SHELL',(0,-6.8,0),.09)
camera=bpy.data.objects.new('Crust detail camera',bpy.data.cameras.new('Crust detail camera'));col.objects.link(camera)
camera.location=(1.7,-9.6,6.7);camera.rotation_euler=(Vector((0,-5.1,.1))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=4.6
light=bpy.data.lights.new('Crust detail softbox','AREA');light.energy=500;light.shape='DISK';light.size=4
lamp=bpy.data.objects.new('Crust detail softbox',light);col.objects.link(lamp);lamp.location=(-2,-6,5)
lamp.rotation_euler=(Vector((0,-5,0))-lamp.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.camera=camera;scene.render.resolution_x=1400;scene.render.resolution_y=1300;scene.cycles.samples=24
scene.render.filepath=str(out/'CrustRefinement.png')
bpy.ops.object.select_all(action='DESELECT');manifest=[]
for obj in bpy.data.collections['UPPER_SHELF_LIFE'].all_objects:
    pos=obj.location.copy();obj.location=(0,0,0);obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/'exports'/f'{obj.name}.fbx'),use_selection=True,object_types={'MESH'},bake_anim=False,add_leaf_bones=False,path_mode='COPY',embed_textures=True,axis_forward='-Z',axis_up='Y',use_triangles=True)
    obj.location=pos;obj.select_set(False)
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
    bm=bmesh.new();bm.from_mesh(m)
    manifest.append({'name':obj.name,'triangles':len(m.loop_triangles),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'degenerate':sum(f.calc_area()<1e-12 for f in bm.faces)})
    bm.free();ev.to_mesh_clear()
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
text=bpy.data.texts.new('refine_crusts.py');text.write(Path(__file__).read_text())
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Odysseyus_UpperShelfLife_v02.blend'))

