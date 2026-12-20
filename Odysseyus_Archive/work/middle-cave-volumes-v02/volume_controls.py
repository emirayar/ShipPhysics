"""Register the Middle Caves panel. Updates volumes, never regenerates the graph."""
import bpy,sys,importlib,json
from pathlib import Path

class MIDDLE_OT_regenerate(bpy.types.Operator):
    bl_idname='middle.regenerate';bl_label='Update Cave Volumes';bl_description='Update volume fields around the unchanged original graph'
    def execute(self,context):
        ctrl=bpy.data.objects.get('MIDDLE / GENERATOR CONTROLS')
        root=Path(ctrl['GENERATOR_SCRIPT']).parent
        if str(root) not in sys.path:sys.path.insert(0,str(root))
        import volume_fields,upgrade_volumes
        importlib.reload(volume_fields);importlib.reload(upgrade_volumes)
        params={k:ctrl[k] for k in volume_fields.DEFAULTS}
        previous=json.loads((root/'volume_fields.json').read_text())['params']
        if abs(params['CAVE VOLUME']-previous['CAVE VOLUME'])<1e-6 and abs(params['SOLID ROCK RATIO']-previous['SOLID ROCK RATIO'])>1e-6:
            params['CAVE VOLUME']=1-params['SOLID ROCK RATIO']
        try:upgrade_volumes.update(params)
        except Exception as exc:self.report({'ERROR'},str(exc));return {'CANCELLED'}
        self.report({'INFO'},'Cave volumes updated. Original graph and Upper terrain preserved.');return {'FINISHED'}

class MIDDLE_OT_view(bpy.types.Operator):
    bl_idname='middle.view';bl_label='Switch Cave Inspection';bl_description='Switch between solid rock and the coloured empty-space volumes'
    def execute(self,context):
        target='MIDDLE / Upper preserved + natural cave networks' if context.scene.name.startswith('REVIEW /') else 'REVIEW / cavity network inspection'
        context.window.scene=bpy.data.scenes[target];return {'FINISHED'}

class MIDDLE_OT_interior(bpy.types.Operator):
    bl_idname='middle.interior';bl_label='Enter Cavern Camera';bl_description='Inspect the real carved rock from inside the large chamber'
    def execute(self,context):
        camera=bpy.data.objects.get('VOLUME V02 / cavern interior')
        if not camera:return {'CANCELLED'}
        context.window.scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks'];context.window.scene.camera=camera
        for area in context.screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
        return {'FINISHED'}

class MIDDLE_OT_surface_entry(bpy.types.Operator):
    bl_idname='middle.surface_entry';bl_label='View Upper Entrance';bl_description='Show the next of the six open Upper-to-Middle entrances'
    def execute(self,context):
        ctrl=bpy.data.objects['MIDDLE / GENERATOR CONTROLS'];index=(int(ctrl.get('ENTRANCE VIEW INDEX',4))+1)%6
        camera=bpy.data.objects.get(f'VOLUME V02 / Upper entrance {index:02}')
        if not camera:return {'CANCELLED'}
        ctrl['ENTRANCE VIEW INDEX']=index
        context.window.scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks'];context.window.scene.camera=camera
        for area in context.screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
        self.report({'INFO'},f'Upper entrance {index+1} / 6');return {'FINISHED'}

class MIDDLE_PT_controls(bpy.types.Panel):
    bl_label='Middle Cave Volumes';bl_idname='MIDDLE_PT_controls';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Middle Caves'
    def draw(self,context):
        l=self.layout;o=bpy.data.objects.get('MIDDLE / GENERATOR CONTROLS')
        if not o:return
        l.label(text='Original graph preserved',icon='LOCKED')
        l.label(text='194 nodes / 206 paths / 20 loops')
        l.operator('middle.regenerate',icon='FILE_REFRESH');l.operator('middle.view',icon='HIDE_OFF');l.operator('middle.interior',icon='CAMERA_DATA')
        l.operator('middle.surface_entry',icon='CAMERA_DATA')
        for k in ('CAVE SCALE','TUNNEL MIN RADIUS','TUNNEL MAX RADIUS','TUNNEL WIDTH VARIATION','CHAMBER MIN SIZE','CHAMBER MAX SIZE','CHAMBER SIZE VARIATION','CAVE ROUGHNESS'):
            l.prop(o,'["'+k+'"]',text=k.title())
        b=l.box();b.label(text='Local volume target (approximate)')
        b.prop(o,'["CAVE VOLUME"]',text='Cave Volume');b.prop(o,'["SOLID ROCK RATIO"]',text='Solid Rock Ratio')
        b.label(text='0.20 = 20%; paired on Update')
        for k in ('ROCK WEB THICKNESS','ROOF THICKNESS','VOXEL SIZE'):l.prop(o,'["'+k+'"]',text=k.title()+' (m)')
        l.label(text='Coloured shapes = empty cave space')

class MIDDLE_PT_graph_settings(bpy.types.Panel):
    bl_label='Graph settings (future generation)';bl_idname='MIDDLE_PT_graph_settings';bl_parent_id='MIDDLE_PT_controls'
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Middle Caves';bl_options={'DEFAULT_CLOSED'}
    def draw(self,context):
        l=self.layout;o=bpy.data.objects.get('MIDDLE / GENERATOR CONTROLS')
        if not o:return
        l.label(text='Stored for a future graph generation.')
        l.label(text='Volume Update does not use these.')
        for k in ('WORLD SEED','CAVE NETWORK DENSITY','TUNNEL LENGTH','BRANCH PROBABILITY','LOOP PROBABILITY','DEAD END PROBABILITY','VERTICAL SHAFT PROBABILITY','LOWER EXIT PROBABILITY'):
            l.prop(o,'["'+k+'"]',text=k.title())

def register():
    for name in ('MIDDLE_PT_graph_settings','MIDDLE_PT_controls','MIDDLE_OT_regenerate','MIDDLE_OT_view','MIDDLE_OT_interior','MIDDLE_OT_surface_entry'):
        old=getattr(bpy.types,name,None)
        if old:
            try:bpy.utils.unregister_class(old)
            except RuntimeError:pass
    for cls in (MIDDLE_OT_regenerate,MIDDLE_OT_view,MIDDLE_OT_interior,MIDDLE_OT_surface_entry,MIDDLE_PT_controls,MIDDLE_PT_graph_settings):bpy.utils.register_class(cls)
register()
