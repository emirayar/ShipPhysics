"""Run once in Blender's Text Editor to register the Middle Caves sidebar.
Embedded in the blend; manual registration keeps file opening free of autorun prompts.
"""
import bpy,sys,importlib
from pathlib import Path

class MIDDLE_OT_regenerate(bpy.types.Operator):
    bl_idname='middle.regenerate';bl_label='Regenerate Middle';bl_description='Regenerate graph, paths, chambers and rock cavities from the current settings; preserve the Upper generator'
    def execute(self,context):
        ctrl=bpy.data.objects.get('MIDDLE / GENERATOR CONTROLS')
        if not ctrl:return {'CANCELLED'}
        root=Path(ctrl['GENERATOR_SCRIPT']).parent
        if str(root) not in sys.path:sys.path.insert(0,str(root))
        import plan_network,build_middle
        importlib.reload(plan_network);importlib.reload(build_middle)
        params={k:ctrl[k] for k in plan_network.DEFAULTS}
        try:
            build_middle.build(params)
        except Exception as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        self.report({'INFO'},'Middle regenerated. Upper generator preserved.');return {'FINISHED'}

class MIDDLE_OT_view(bpy.types.Operator):
    bl_idname='middle.view';bl_label='Switch Cave Inspection';bl_description='Toggle solid rock and positive cavity inspection volumes'
    def execute(self,context):
        target='MIDDLE / Upper preserved + natural cave networks' if context.scene.name.startswith('REVIEW /') else 'REVIEW / cavity network inspection'
        scene=bpy.data.scenes.get(target)
        if not scene:return {'CANCELLED'}
        context.window.scene=scene
        return {'FINISHED'}

class MIDDLE_PT_controls(bpy.types.Panel):
    bl_label='Middle Cave Network';bl_idname='MIDDLE_PT_controls';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Middle Caves'
    def draw(self,context):
        l=self.layout;o=bpy.data.objects.get('MIDDLE / GENERATOR CONTROLS')
        if not o:l.label(text='Open a Middle Caves blend.');return
        l.label(text='Edit settings, then regenerate.')
        for k in ('WORLD SEED','CAVE NETWORK DENSITY','CAVE ENTRANCE COUNT','ENTRANCE SIZE','CAVE NODE COUNT','CHAMBER SIZE','TUNNEL LENGTH','TUNNEL WIDTH','BRANCH PROBABILITY','DEAD END PROBABILITY','LOOP PROBABILITY','VERTICAL SHAFT PROBABILITY','LOWER EXIT PROBABILITY','CAVE DEPTH','CAVE ROUGHNESS','GEOLOGICAL INFLUENCE','FAULT INFLUENCE'):
            l.prop(o,'["'+k+'"]',text=k.title())
        l.operator('middle.regenerate',icon='FILE_REFRESH');l.separator();l.operator('middle.view',icon='HIDE_OFF')
        l.label(text='Inspection volumes represent empty space.')

def register():
    for cls in (MIDDLE_OT_regenerate,MIDDLE_OT_view,MIDDLE_PT_controls):
        old=getattr(bpy.types,cls.__name__,None)
        if old:
            try:bpy.utils.unregister_class(old)
            except RuntimeError:pass
        bpy.utils.register_class(cls)
register()
