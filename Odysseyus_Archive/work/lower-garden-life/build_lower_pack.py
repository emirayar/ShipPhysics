import bpy, math, random, json, bmesh
from pathlib import Path
from mathutils import Vector
OUT=Path(r'C:/Users/emira/Documents/ChatGPT/Odysseyus/work/lower-garden-life')
# The inspected startup scene is preserved before creating the standalone pack.
assert (bpy.data.filepath=='' or bpy.data.filepath.endswith('BeforePack_DefaultScene.blend')) and set(o.name for o in bpy.data.objects)=={'Cube','Camera','Light'}
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'BeforePack_DefaultScene.blend'))
bpy.ops.wm.read_homefile(use_empty=True,use_factory_startup=True)
scene=bpy.context.scene;scene.name='Lower Garden Life - Asset Studio'
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
assets=bpy.data.collections.new('LOWER_GARDEN_LIFE');scene.collection.children.link(assets)
studio=bpy.data.collections.new('STUDIO_preview_only');scene.collection.children.link(studio)

def mat(name,color,emission=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.63
    if emission:
        p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
    m['unity_emission_strength']=emission
    return m
palette=[
 [mat('Fan - burnt coral',(.52,.075,.028)),mat('Fan - tangerine growth',(.9,.26,.045))],
 [mat('Sponge - cobalt',(.025,.12,.4)),mat('Sponge - turquoise rim',(.045,.58,.53))],
 [mat('Feather - deep violet',(.20,.035,.32)),mat('Feather - golden filaments',(.76,.36,.055))],
 [mat('Polyp - petrol teal',(.025,.24,.23)),mat('Polyp - mint luminous tips',(.23,.75,.52),.18)],
 [mat('Tunicate - mulberry',(.28,.045,.19)),mat('Tunicate - amber luminous lip',(.92,.32,.065),.12)]
]

class Geometry:
    def __init__(self):self.v=[];self.f=[];self.m=[]
    def face(self,ids,material=0):self.f.append(tuple(ids));self.m.append(material)
    def tube(self,path,radii,sides=7,tip=False,body=0):
        start=len(self.v)
        for j,p in enumerate(path):
            p=Vector(p);t=(Vector(path[min(j+1,len(path)-1)])-Vector(path[max(0,j-1)])).normalized()
            ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((1,0,0));u=t.cross(ref).normalized();w=t.cross(u).normalized()
            for k in range(sides):a=k*math.tau/sides;self.v.append(tuple(p+radii[j]*(math.cos(a)*u+math.sin(a)*w)))
        for j in range(len(path)-1):
            for k in range(sides):
                a=start+j*sides+k;b=start+j*sides+(k+1)%sides
                self.face((a,b,b+sides,a+sides),1 if tip and j>=len(path)-3 else body)
        self.face(tuple(start+k for k in reversed(range(sides))),body)
        end=start+(len(path)-1)*sides;self.face(tuple(end+k for k in range(sides)),1 if tip else body)
    def vessel(self,center,height,radius,lean,seed,sides=20):
        # Closed thick-walled body with an open mouth and a recessed inner wall.
        profile=[(.0,.55),(.06,.72),(.23,1),(.5,1.08),(.76,.88),(.94,.77),(1,.91),(1,.69),(.91,.58),(.6,.72),(.22,.63),(.08,.28)]
        start=len(self.v)
        for j,(z,r) in enumerate(profile):
            for k in range(sides):
                a=k*math.tau/sides;wav=1+.055*math.sin(5*a+seed)+.025*math.sin(9*a+z*5)
                self.v.append((center[0]+math.cos(a)*r*radius*wav+lean[0]*z*z,center[1]+math.sin(a)*r*radius*wav+lean[1]*z*z,z*height))
        for j in range(len(profile)):
            for k in range(sides):self.face((start+j*sides+k,start+j*sides+(k+1)%sides,start+(j+1)%len(profile)*sides+(k+1)%sides,start+(j+1)%len(profile)*sides+k),1 if j in [5,6,7] else 0)
    def object(self,name,col,mats):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update()
        for m in mats:mesh.materials.append(m)
        for p,index in zip(mesh.polygons,self.m):p.material_index=index;p.use_smooth=True
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        uv=mesh.uv_layers.new(name='UVMap')
        for p in mesh.polygons:
            axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
            for li in p.loop_indices:
                co=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(co[axes[0]],co[axes[1]])
        o=bpy.data.objects.new(name,mesh);col.objects.link(o);o.asset_mark();o['scope']='Fictional lower-garden fauna, not a biological species reconstruction';o['origin']='Attachment base, metres, Blender Z up';return o

def fan(variant):
    g=Geometry();r=random.Random(440+variant);height=.85+variant*.14
    trunk=[(0,0,0),(.02,0,.18),(0,.02,.34)];g.tube(trunk,[.065,.05,.035],9)
    for branch in range(9+variant*2):
        spread=(branch/(8+variant*2)-.5)*1.22
        path=[]
        for j in range(7):
            t=j/6;path.append((spread*t**.8,.045*math.sin(t*5+branch),.18+(height-.18)*t*(.85+.15*math.cos(spread*2))))
        g.tube(path,[.024*(1-j/8)+.004 for j in range(7)],7,True)
        for node in [2,3,4,5]:
            p=Vector(path[node]);side=-1 if branch%2==0 else 1;length=r.uniform(.10,.22)
            twig=[tuple(p+Vector((side*length*t,.025*math.sin(t*3),length*t*.9))) for t in [0,.3,.65,1]]
            g.tube(twig,[.012,.01,.007,.003],6,True)
    return g

def sponges(variant):
    g=Geometry();r=random.Random(551+variant)
    for i in range(3+variant):
        angle=i*2.399;distance=.10+.055*i;x=math.cos(angle)*distance;y=math.sin(angle)*distance
        g.vessel((x,y),r.uniform(.42,.95),r.uniform(.075,.135),(x*.45,y*.45),i+variant)
    return g

def feather(variant):
    g=Geometry();r=random.Random(662+variant)
    for stalk in range(3+variant):
        a=stalk*2.399;h=r.uniform(.55,1.1);lean=Vector((math.cos(a)*.25,math.sin(a)*.25,0));base=Vector((math.cos(a)*.075,math.sin(a)*.075,0))
        path=[tuple(base+lean*(t*t)+Vector((0,0,h*t))) for t in [0,.15,.3,.45,.6,.75,.9,1]]
        g.tube(path,[.018*(1-j/10)+.003 for j in range(8)],7)
        side=Vector((math.cos(a+math.pi/2),math.sin(a+math.pi/2),0))
        for j in range(2,13):
            t=j/14;p=base+lean*t*t+Vector((0,0,h*t));length=.20*math.sin(t*math.pi)**.7
            for sign in [-1,1]:
                strand=[tuple(p+side*sign*length*u+Vector((0,0,.07*u*u))) for u in [0,.35,.7,1]]
                g.tube(strand,[.009,.007,.005,.0025],5,False,1 if j%3 else 0)
    return g

def crown(variant):
    g=Geometry();r=random.Random(773+variant)
    for head in range(3+variant):
        a=head*2.399;radius=.13+.03*head;base=Vector((radius*math.cos(a),radius*math.sin(a),0));h=r.uniform(.17,.34)
        g.tube([tuple(base),tuple(base+Vector((0,0,h)))],[.045,.065],10)
        for arm in range(12+variant*2):
            theta=arm*math.tau/(12+variant*2);reach=r.uniform(.14,.22);path=[]
            for j in range(8):
                t=j/7;extent=reach*math.sin(t*math.pi*.65)
                path.append(tuple(base+Vector((math.cos(theta)*extent,math.sin(theta)*extent,h+.23*t-.10*t*t))))
            g.tube(path,[.013*(1-j/10)+.003 for j in range(8)],6,True)
    return g

def lantern(variant):
    g=Geometry();r=random.Random(884+variant)
    for i in range(4+variant):
        a=i*2.399;d=.06+.06*i;x=math.cos(a)*d;y=math.sin(a)*d
        g.vessel((x,y),r.uniform(.22,.46),r.uniform(.075,.115),(x*.25,y*.25),i+3,sides=18)
    return g

family_names=['FanCoral','TubeSponge','FeatherColony','CrownPolyp','LanternTunicate']
makers=[fan,sponges,feather,crown,lantern];objects=[];manifest=[]
for family,(name,maker) in enumerate(zip(family_names,makers)):
    col=bpy.data.collections.new(f'{family+1:02}_{name}');assets.children.link(col)
    for variant in range(3):
        o=maker(variant).object(f'LGL_{name}_{variant+1:02}',col,palette[family]);o.location=(family*2.1,variant*2.1,0)
        o['family']=name;o['variant']=variant+1;o['emission']='Small tip/lip surfaces only' if family>=3 else 'None';objects.append(o)

# Labelled neutral studio is separate from all exported assets.
slate=mat('Studio - blue slate',(.035,.055,.075));ink=mat('Studio - lettering',(.62,.74,.77))
def move(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    studio.objects.link(o)
for o in objects:
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.83,depth=.07,location=(o.location.x,o.location.y,-.065));ped=bpy.context.view_layer.objects.active;move(ped);ped.name='Display plinth';ped.data.materials.append(slate)
def label(text,x,y,size):
    c=bpy.data.curves.new(text,'FONT');c.body=text;c.size=size;c.align_x='CENTER';o=bpy.data.objects.new(text,c);studio.objects.link(o);o.location=(x,y,-.01);c.materials.append(ink)
for i,name in enumerate(['EMBER FANS','AZURE CHIMNEYS','VIOLET FEATHERS','MINT CROWNS','AMBER LANTERNS']):
    label(name,i*2.1,-1.15,.14)
    for v in range(3):label(f'{v+1:02}',i*2.1,v*2.1-.77,.10)
label('LOWER GARDEN  /  15 MODULAR LIFE ASSETS',4.2,5.6,.24)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.11));floor=bpy.context.view_layer.objects.active;move(floor);floor.name='Studio floor';floor.data.materials.append(mat('Studio floor matte',(.012,.022,.03)))
world=bpy.data.worlds.new('Deep studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.06,.09,1);world.node_tree.nodes['Background'].inputs[1].default_value=.28
def area(name,loc,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=loc;o.rotation_euler=(Vector((4.2,2,0))-o.location).to_track_quat('-Z','Y').to_euler();return o
lights=[area('Studio key',(0,-3,8),1500,7),area('Studio fill',(10,2,6),1000,6),area('Studio rim',(3,8,6),1700,5)]
d=bpy.data.cameras.new('Pack overview');camera=bpy.data.objects.new('Pack overview',d);studio.objects.link(camera);camera.location=(5,-10,13);camera.rotation_euler=(Vector((4.2,2.1,.1))-camera.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=12.3;scene.camera=camera
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG'
# Validate and export at attachment origin, leaving the display layout intact.
bpy.ops.object.select_all(action='DESELECT')
for o in objects:
    mesh=o.data;mesh.calc_loop_triangles();bm=bmesh.new();bm.from_mesh(mesh)
    entry={'name':o.name,'family':o['family'],'triangles_LOD0':len(mesh.loop_triangles),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'degenerate_faces':sum(f.calc_area()<1e-12 for f in bm.faces),'dimensions_m':list(o.dimensions),'emission':o['emission']};bm.free()
    assert entry['nonmanifold_edges']==0 and entry['degenerate_faces']==0,entry
    pos=o.location.copy();o.location=(0,0,0);o.select_set(True);bpy.context.view_layer.objects.active=o
    for lod in [0,1]:
        modifier=None
        if lod:modifier=o.modifiers.new('Export LOD1','DECIMATE');modifier.ratio=.48
        bpy.ops.export_scene.fbx(filepath=str(OUT/'exports'/f'LOD{lod}'/f'{o.name}.fbx'),use_selection=True,object_types={'MESH'},bake_anim=False,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',use_triangles=True)
        if modifier:
            evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get());low=evaluated.to_mesh();low.calc_loop_triangles();entry['triangles_LOD1']=len(low.loop_triangles);evaluated.to_mesh_clear();o.modifiers.remove(modifier)
    o.location=pos;o.select_set(False);manifest.append(entry)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
(OUT/'materials.json').write_text(json.dumps([{'name':m.name,'base_color_linear':list(m.diffuse_color),'emission_strength':m.get('unity_emission_strength',0)} for group in palette for m in group],indent=2))
script=bpy.data.texts.new('build_lower_pack.py');script.write(Path(__file__).read_text())
scene.render.filepath=str(OUT/'LowerGarden_Overview.png');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Odysseyus_LowerGardenLife_v01.blend'))
result={'saved':bpy.data.filepath,'assets':len(objects),'triangles':sum(m['triangles_LOD0'] for m in manifest),'manifest':manifest}

