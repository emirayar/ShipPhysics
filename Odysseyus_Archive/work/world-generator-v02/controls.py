"""Alt-P registers the Neralit sidebar. Only generated data is affected."""
import bpy,sys,json,subprocess
from pathlib import Path
from bpy.props import IntProperty,EnumProperty,FloatProperty
ROOT=Path(__file__).resolve().parent if '__file__' in globals() else Path(bpy.context.scene['generator_root'])
sys.path.insert(0,str(ROOT))
from fields import World,Config
from library import build_cell,mesh_object,collection
from build import set_input

def cfg():
    return Config(**json.loads(bpy.data.scenes['00 / WORLD 10km / geological structure']['neralit_config']))

def export_cell(x,y,lod=1):
    world=bpy.data.scenes['00 / WORLD 10km / geological structure'];previous=bpy.context.window.scene;bpy.context.window.scene=world
    out=ROOT/'exports'/f'CELL_{x:02}_{y:02}'/f'LOD{lod}';out.mkdir(parents=True,exist_ok=True)
    settings=cfg();w=World(settings);step=[25,50,100,200][lod]
    temp=collection('EXPORT / temporary');gn=bpy.data.node_groups['WORLD_GENERATOR'];mat=bpy.data.materials['V02 / glacial bedrock and sediment']
    c,metadata=build_cell(w,x,y,step,temp,mat,gn,scatter=.015 if lod<2 else .003 if lod==2 else 0.)
    names={o.name for o in c.objects};bpy.context.view_layer.update();placements=[]
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.parent and i.parent.original.name in names:
            placements.append({'asset':i.object.original.name,'matrix_blender_z_up':[list(row) for row in i.matrix_world]})
    (out/'placements.json').write_text(json.dumps({'seed':settings.seed,'metres':True,'coordinate_system':'Blender Z up; transform to Unity Y up on import','instances':placements},indent=2),encoding='utf8')
    (out/'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf8')
    # Editable GN cell retains collection references and source meshes inside the library.
    bpy.data.libraries.write(str(out/'cell.blend'),{c},fake_user=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in c.objects:
        o.modifiers.clear();o.select_set(True)
    bpy.context.view_layer.objects.active=next(iter(c.objects))
    bpy.ops.export_scene.fbx(filepath=str(out/'terrain.fbx'),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,bake_anim=False,axis_forward='-Z',axis_up='Y',use_triangles=True)
    for o in list(c.objects):
        me=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if me.users==0:bpy.data.meshes.remove(me)
    bpy.data.collections.remove(c);bpy.data.collections.remove(temp);bpy.context.window.scene=previous
    return {'lod':lod,'triangles':metadata['Triangles'],'placements':len(placements),'directory':str(out)}

def export_prototypes():
    out=ROOT/'exports'/'prototypes';out.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene;bank=bpy.data.collections['ASSET_LIBRARY / existing models / unlinked from world'];report=[]
    bpy.ops.object.select_all(action='DESELECT')
    seen=set()
    for c in bank.children:
        if c.name.endswith(('_LOD2','_LOD3')):continue
        for o in c.objects:
            if o.name in seen:continue
            seen.add(o.name);scene.collection.objects.link(o);o.select_set(True);bpy.context.view_layer.objects.active=o
            bpy.ops.export_scene.fbx(filepath=str(out/(o.name.replace('/','_')+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Z',axis_up='Y',use_triangles=True)
            o.select_set(False);scene.collection.objects.unlink(o);report.append(o.name)
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8');return len(report)

class NERALITV2_Settings(bpy.types.PropertyGroup):
    seed:IntProperty(name='New World Seed',default=849231,min=0,max=2147483647)
    x:IntProperty(name='Cell X',default=4,min=0,max=9)
    y:IntProperty(name='Cell Y',default=5,min=0,max=9)
    lod:EnumProperty(name='Export LOD',items=[('0','LOD0 / 25 m',''),('1','LOD1 / 50 m',''),('2','LOD2 / 100 m',''),('3','LOD3 / 200 m','')],default='1')
    density:FloatProperty(name='Live visible density',default=1,min=0,max=3)

class NERALITV2_OT_export(bpy.types.Operator):
    bl_idname='neralitv2.export';bl_label='Export cell / Blend + FBX + placements'
    def execute(self,context):
        s=context.scene.neralit_v2;r=export_cell(s.x,s.y,int(s.lod));self.report({'INFO'},r['directory']);return {'FINISHED'}

class NERALITV2_OT_density(bpy.types.Operator):
    bl_idname='neralitv2.density';bl_label='Apply density to this habitat'
    def execute(self,context):
        for o in context.scene.objects:
            for m in o.modifiers:
                if m.type=='NODES':set_input(m,'Viewport Scatter',context.scene.neralit_v2.density)
        return {'FINISHED'}

class NERALITV2_OT_seed(bpy.types.Operator):
    bl_idname='neralitv2.seed';bl_label='Generate another seed in background'
    def execute(self,context):
        seed=context.scene.neralit_v2.seed;folder=ROOT/'seeds'/str(seed);folder.mkdir(parents=True,exist_ok=True)
        log=open(folder/'build.log','w',encoding='utf8')
        subprocess.Popen([bpy.app.binary_path,'--background','--factory-startup','--python',str(ROOT/'build.py'),'--','--world','--seed',str(seed),'--output',str(folder)],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        self.report({'INFO'},'Building to '+str(folder)+'; current scene is preserved.');return {'FINISHED'}

class NERALITV2_PT_panel(bpy.types.Panel):
    bl_label='Neralit / Physical World v02';bl_idname='NERALITV2_PT_panel';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Neralit'
    def draw(self,context):
        l=self.layout;s=context.scene.neralit_v2
        l.label(text='Scenes: 00 World / 01 Upper / 02 Lower')
        l.prop(s,'density');l.operator('neralitv2.density');l.separator();l.prop(s,'seed');l.operator('neralitv2.seed')
        l.separator();r=l.row();r.prop(s,'x');r.prop(s,'y');l.prop(s,'lod');l.operator('neralitv2.export')
        l.label(text='Editable cell + mesh + instance manifest')

def register():
    for cls in [NERALITV2_Settings,NERALITV2_OT_export,NERALITV2_OT_density,NERALITV2_OT_seed,NERALITV2_PT_panel]:
        old=getattr(bpy.types,cls.__name__,None)
        if old:
            try:bpy.utils.unregister_class(old)
            except:pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.neralit_v2=bpy.props.PointerProperty(type=NERALITV2_Settings)

if __name__=='__main__':register()
