import bpy,math,random,json,bmesh
from pathlib import Path
from mathutils import Vector
OUT=Path(r'C:/Users/emira/Documents/ChatGPT/Odysseyus/work/bush-life')
assert not bpy.data.is_dirty, 'Preserve pending Blender edits first'
bpy.ops.wm.read_homefile(use_empty=True,use_factory_startup=True)
scene=bpy.context.scene;scene.name='Odysseyus Bush Life';scene.unit_settings.system='METRIC'
assets=bpy.data.collections.new('BUSH_LIFE');scene.collection.children.link(assets)
studio=bpy.data.collections.new('PREVIEW_ONLY');scene.collection.children.link(studio)
source=Path(r'C:/Users/emira/Documents/ChatGPT/Odysseyus/work/lower-garden-life/build_lower_pack.py').read_text(encoding='utf-8-sig')
exec(source[source.index('def mat('):source.index('palette=')])
exec(source[source.index('class Geometry:'):source.index('def fan(')])
configs=[('Upper_Olive',(.085,.14,.035),(.24,.27,.065),0),('Upper_Burgundy',(.17,.035,.065),(.28,.10,.11),0),('Lower_Rose',(.48,.025,.14),(.9,.14,.34),.075),('Lower_Turquoise',(.015,.28,.28),(.05,.75,.45),.065),('Lower_Gold',(.50,.14,.015),(.95,.51,.035),.055),('Lower_Violet',(.18,.025,.4),(.49,.16,.85),.075)]
metadata=[];objects=[]
for family,(name,body,tip,emission) in enumerate(configs):
    mats=[mat(name+' Body',body),mat(name+' Tips',tip,emission)]
    for variant in range(3):
        rng=random.Random(1488+family*17+variant*139);g=Geometry();height=.7+variant*.23
        for stem in range(7+variant*2):
            angle=stem*math.tau/(7+variant*2)+rng.uniform(-.25,.25);spread=rng.uniform(.23,.48)*(1+variant*.12);h=height*rng.uniform(.67,1.08)
            path=[Vector((math.cos(angle)*spread*(j/6)**1.3,math.sin(angle)*spread*(j/6)**1.3,h*j/6)) for j in range(7)]
            g.tube(path,[.022*(1-j/7)+.003 for j in range(7)],6,True)
            for node in range(2,6):
                p=path[node]
                for side in [-1,1]:
                    a=angle+side*rng.uniform(.7,1.3);length=rng.uniform(.16,.28)*(1-node/9)
                    end=p+Vector((math.cos(a)*length,math.sin(a)*length,.12))
                    twig=[p,p.lerp(end,.48)+Vector((0,0,-.025)),end];g.tube(twig,[.010,.007,.003],5,True)
                    # Thick, curved frond blades provide a bush silhouette rather than bare sticks.
                    for t in [.40,.70,1.0]:
                        base=p.lerp(end,t);axis=Vector((math.cos(a)*.09,math.sin(a)*.09,.13))*rng.uniform(.7,1.25)
                        width=Vector((-math.sin(a),math.cos(a),0))*rng.uniform(.023,.040)
                        pts=[base,base+axis*.45+width,base+axis,base+axis*.45-width]
                        start=len(g.v)
                        for layer in [-1,1]:
                            for q in pts:g.v.append(tuple(q+Vector((0,0,layer*.003))))
                        g.face((start+3,start+2,start+1,start),0);g.face((start+4,start+5,start+6,start+7),1 if t==1 else 0)
                        for k in range(4):g.face((start+k,start+(k+1)%4,start+(k+1)%4+4,start+k+4),0)
        obj=g.object(f'BSH_{name}_{variant+1:02}',assets,mats);obj['scope']='Upper cold-water or fictional lower-garden bush colony';obj.location=(family*1.7,variant*1.8,0);objects.append(obj)
        metadata.append({'name':obj.name,'family':name,'body':list(body),'tip':list(tip),'emission':emission})
for lod in [0,1]:(OUT/'exports'/f'LOD{lod}').mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for o in objects:
    pos=o.location.copy();o.location=(0,0,0);o.select_set(True);bpy.context.view_layer.objects.active=o
    for lod in [0,1]:
        mod=None
        if lod:mod=o.modifiers.new('LOD1 export','DECIMATE');mod.ratio=.46
        bpy.ops.export_scene.fbx(filepath=str(OUT/'exports'/f'LOD{lod}'/(o.name+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Z',axis_up='Y',use_triangles=True)
        if mod:o.modifiers.remove(mod)
    o.location=pos;o.select_set(False)
(OUT/'manifest.json').write_text(json.dumps({'items':metadata},indent=2))
slate=mat('Studio slate',(.035,.055,.07))
for o in objects:
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.72,depth=.05,location=(o.location.x,o.location.y,-.04));ped=bpy.context.view_layer.objects.active
    for c in list(ped.users_collection):c.objects.unlink(ped)
    studio.objects.link(ped);ped.data.materials.append(slate)
world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[1].default_value=.3
for loc,power,size in [((2,-3,8),1300,7),((8,5,8),1500,6)]:
    d=bpy.data.lights.new('Studio softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new('Studio softbox',d);studio.objects.link(o);o.location=loc;o.rotation_euler=(Vector((4,2,0))-o.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Overview');o=bpy.data.objects.new('Overview',d);studio.objects.link(o);o.location=(5,-9,11);o.rotation_euler=(Vector((4.2,1.8,.3))-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=11.1;scene.camera=o
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'BushLife_Overview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Odysseyus_BushLife_v01.blend'))
result={'saved':bpy.data.filepath,'assets':len(objects),'triangles':sum(len(o.data.polygons)*2 for o in objects)}
