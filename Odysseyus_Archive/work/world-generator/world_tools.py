"""Run this text once (Alt-P) in the generated .blend to register Neralit sidebar.
Geology is rebuilt explicitly; distribution controls on GN modifiers remain live.
"""
import bpy,sys,json
from pathlib import Path
from bpy.props import IntProperty,FloatProperty,StringProperty,EnumProperty
ROOT=Path(bpy.context.scene.get('generator_root',Path(__file__).resolve().parent if '__file__' in globals() else '.'))
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from geology import World,Config
from build_world import build_cell,group,node

def set_input(mod,name,value):
    for i in mod.node_group.interface.items_tree:
        if i.item_type=='SOCKET' and i.in_out=='INPUT' and i.name==name:
            getattr(mod.properties.inputs,i.identifier).value=value;return
    raise KeyError(name)

def get_config(scene):return Config(**json.loads(scene['neralit_config']))

def remove_cell(c):
    assert c.name.startswith('CELL_')
    for o in list(c.objects):
        mesh=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if mesh and mesh.users==0:bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(c)

def export_cell(ix,iy,lod=1,out=None):
    """Independent generation, evaluated FBX + raw metre/Z-up instance manifest + source blend.
    Temporary generated cell is removed; current world and source assets stay intact.
    """
    out=Path(out or ROOT/'exports')/f'CELL_{ix:02}_{iy:02}'/f'LOD{lod}';out.mkdir(parents=True,exist_ok=True)
    cfg=get_config(bpy.context.scene);w=World(cfg);step=[25,50,100,200][lod]
    parent=bpy.data.collections.new('EXPORT_TEMP');bpy.context.scene.collection.children.link(parent)
    gn=bpy.data.node_groups['WORLD_GENERATOR'];mat=bpy.data.materials['GEOLOGY / blended biome mineral sediment']
    # Each export gets an independent GN copy so viewport asset bindings are untouched.
    export_gn=gn.copy();export_gn.name='EXPORT_WORLD'
    for n in export_gn.nodes:
        if n.bl_idname=='GeometryNodeGroup' and 'Assets' in n.inputs:
            old=n.inputs['Assets'].default_value
            stem=old.name.split('_LOD')[0];target=stem+(f'_LOD{lod}' if lod else '')
            n.inputs['Assets'].default_value=bpy.data.collections.get(target,old)
    c=None
    try:
        c,meta=build_cell(w,ix,iy,step,parent,mat,export_gn,scatter=.04 if lod<2 else .008 if lod==2 else 0)
        bpy.context.view_layer.update()
        instances=[];names={o.name for o in c.objects}
        for inst in bpy.context.evaluated_depsgraph_get().object_instances:
            if inst.is_instance and inst.parent and inst.parent.original.name in names:
                instances.append({'asset':inst.object.original.name,'matrix_world_z_up':[list(row) for row in inst.matrix_world]})
        (out/'instances.json').write_text(json.dumps({'seed':cfg.seed,'units':'metres','coordinates':'Blender Z up; FBX mesh converts to Unity Y up','instances':instances},indent=2),encoding='utf8')
        (out/'metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
        bpy.data.libraries.write(str(out/'cell.blend'),{c},fake_user=True)
        realize,a,b=group('EXPORT_ONLY / realize instances',[('Geometry','NodeSocketGeometry',None)])
        r=node(realize,'GeometryNodeRealizeInstances');realize.links.new(a.outputs['Geometry'],r.inputs['Geometry']);realize.links.new(r.outputs['Geometry'],b.inputs['Geometry'])
        bpy.ops.object.select_all(action='DESELECT')
        for o in c.objects:
            m=o.modifiers.new('Export only realization','NODES');m.node_group=realize;o.select_set(True)
        bpy.context.view_layer.objects.active=next(iter(c.objects))
        bpy.ops.export_scene.fbx(filepath=str(out/'environment.fbx'),use_selection=True,object_types={'MESH'},
            bake_anim=False,axis_forward='-Z',axis_up='Y',use_triangles=True,use_mesh_modifiers=True)
        return {'path':str(out),'instances':len(instances),'triangles':meta['Triangles']}
    finally:
        if c:remove_cell(c)
        bpy.data.collections.remove(parent)
        if export_gn.users==0:bpy.data.node_groups.remove(export_gn)

class NERALIT_Settings(bpy.types.PropertyGroup):
    seed:IntProperty(name='World Seed',default=849231,min=0,max=2147483647)
    cell_x:IntProperty(name='Cell X',default=5,min=0,max=9)
    cell_y:IntProperty(name='Cell Y',default=4,min=0,max=9)
    lod:EnumProperty(name='LOD',items=[('0','LOD0 / 25 m','Close geology'),('1','LOD1 / 50 m','Medium'),('2','LOD2 / 100 m','Far'),('3','LOD3 / 200 m','Distant')],default='1')
    fault_density:FloatProperty(name='Fault Density',default=1,min=0,max=2)
    cave_density:FloatProperty(name='Cave Density / radius',default=1,min=0,max=2)
    geological_activity:FloatProperty(name='Geological Activity',default=1,min=0,max=3)
    hydrothermal_activity:FloatProperty(name='Hydrothermal Activity',default=1,min=0,max=3)
    biome_density:FloatProperty(name='Biome Life Density',default=1,min=0,max=3)
    coral_density:FloatProperty(name='Coral Density',default=1,min=0,max=5)
    plant_density:FloatProperty(name='Plant Density',default=1,min=0,max=5)
    rock_density:FloatProperty(name='Rock Density',default=1,min=0,max=5)
    neralit_density:FloatProperty(name='Neralit Density',default=1,min=0,max=5)

class NERALIT_OT_rebuild(bpy.types.Operator):
    bl_idname='neralit.rebuild';bl_label='Regenerate World / 100 cells';bl_description='Recompute the entire global topology and masks using these settings; may take several minutes'
    def execute(self,context):
        s=context.scene.neralit_settings;cfg=Config(**{k:getattr(s,k) for k in Config.__dataclass_fields__ if hasattr(s,k)})
        w=World(cfg);parent=bpy.data.collections['WORLD / 100 independently generated cells'];mat=bpy.data.materials['GEOLOGY / blended biome mineral sediment'];gn=bpy.data.node_groups['WORLD_GENERATOR']
        for item in gn.interface.items_tree:
            if item.item_type=='SOCKET' and item.in_out=='INPUT' and item.name=='Seed':item.default_value=cfg.seed
        # Existing generated cells only. Assets and unrelated collections never removed.
        metas=[]
        for x in range(10):
            for y in range(10):
                name=f'CELL_{x:02}_{y:02}';old=bpy.data.collections.get(name)
                # Generate first, then replace old cell, preserving it if generation fails.
                c,meta=build_cell(w,x,y,50,parent,mat,gn)
                if old:remove_cell(old)
                c.name=name;metas.append(meta)
        context.scene['neralit_config']=json.dumps(cfg.__dict__)
        (ROOT/'cells.json').write_text(json.dumps(metas,indent=2),encoding='utf8')
        marks=bpy.data.collections.get('LANDMARKS / geological locations')
        if marks:
            for o,lm in zip(sorted(marks.objects,key=lambda o:o.name),w.landmarks):o.location=lm['position']
        self.report({'INFO'},'100 cells regenerated. Save As to retain the new world.');return {'FINISHED'}

class NERALIT_OT_cell(bpy.types.Operator):
    bl_idname='neralit.cell';bl_label='Regenerate Selected Cell'
    def execute(self,context):
        s=context.scene.neralit_settings;cfg=get_config(context.scene)
        if any(getattr(s,k)!=getattr(cfg,k) for k in Config.__dataclass_fields__ if hasattr(s,k)):
            self.report({'ERROR'},'Global settings changed: regenerate the whole world to preserve seams.');return {'CANCELLED'}
        name=f'CELL_{s.cell_x:02}_{s.cell_y:02}';old=bpy.data.collections.get(name)
        c,meta=build_cell(World(cfg),s.cell_x,s.cell_y,50,bpy.data.collections['WORLD / 100 independently generated cells'],bpy.data.materials['GEOLOGY / blended biome mineral sediment'],bpy.data.node_groups['WORLD_GENERATOR'])
        if old:remove_cell(old)
        c.name=name;self.report({'INFO'},'Cell regenerated from current global seed.');return {'FINISHED'}

class NERALIT_OT_export(bpy.types.Operator):
    bl_idname='neralit.export';bl_label='Export Cell / FBX + Blend + JSON'
    def execute(self,context):
        s=context.scene.neralit_settings;r=export_cell(s.cell_x,s.cell_y,int(s.lod));self.report({'INFO'},r['path']);return {'FINISHED'}

class NERALIT_OT_view(bpy.types.Operator):
    bl_idname='neralit.view';bl_label='Show World Layer'
    mode:StringProperty(default='ALL')
    def execute(self,context):
        for o in context.scene.objects:
            if 'Layer' not in o:continue
            hide=self.mode!='ALL' and o['Layer']!=self.mode
            if self.mode=='CUTAWAY':
                x,y=map(int,o['Cell ID'].split('_')[1:]);hide=x>=5 and y<5 and o['Layer']!='Lower'
            o.hide_set(hide);o.hide_render=hide
        return {'FINISHED'}

class NERALIT_PT_world(bpy.types.Panel):
    bl_label='Neralit / Physical World';bl_idname='NERALIT_PT_world';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Neralit'
    def draw(self,context):
        l=self.layout;s=context.scene.neralit_settings
        l.label(text='10 x 10 km / 6.2 km depth domain');l.label(text='Global implicit geology + live GN')
        for k in ['seed','fault_density','cave_density','geological_activity','hydrothermal_activity','biome_density','coral_density','plant_density','rock_density','neralit_density']:l.prop(s,k)
        l.operator('neralit.rebuild');l.separator()
        row=l.row();row.prop(s,'cell_x');row.prop(s,'cell_y');l.operator('neralit.cell');l.prop(s,'lod');l.operator('neralit.export')
        l.separator()
        for mode in ['ALL','CUTAWAY','Upper','Middle','Lower']:
            op=l.operator('neralit.view',text=mode);op.mode=mode

CLASSES=[NERALIT_Settings,NERALIT_OT_rebuild,NERALIT_OT_cell,NERALIT_OT_export,NERALIT_OT_view,NERALIT_PT_world]
def register():
    for cls in CLASSES:
        old=getattr(bpy.types,cls.__name__,None)
        if old:
            try:bpy.utils.unregister_class(old)
            except:pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.neralit_settings=bpy.props.PointerProperty(type=NERALIT_Settings)
    cfg=get_config(bpy.context.scene)
    for k in Config.__dataclass_fields__:
        if hasattr(bpy.context.scene.neralit_settings,k):setattr(bpy.context.scene.neralit_settings,k,getattr(cfg,k))

if __name__=='__main__':register()
