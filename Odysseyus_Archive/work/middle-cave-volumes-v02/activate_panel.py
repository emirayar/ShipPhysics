"""Open the V02 review and its controls, without changing any generated geometry."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
assert Path(bpy.data.filepath).resolve()==(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend').resolve()
sys.path.insert(0,str(ROOT))
import volume_fields
ctrl=bpy.data.objects['MIDDLE / GENERATOR CONTROLS']
for k,(lo,hi) in volume_fields.LIMITS.items():
    ctrl.id_properties_ui(k).update(min=lo,max=hi,soft_min=lo,soft_max=hi)
for fn in ('volume_fields.py','upgrade_volumes.py','volume_controls.py'):
    text=bpy.data.texts.get(fn)
    if text:text.clear();text.write((ROOT/fn).read_text(encoding='utf-8'))
    else:text=bpy.data.texts.load(str(ROOT/fn))
    text.use_module=False
exec(compile((ROOT/'volume_controls.py').read_text(),str(ROOT/'volume_controls.py'),'exec'),{'__name__':'__main__'})
review=bpy.data.scenes['REVIEW / cavity network inspection'];bpy.context.window.scene=review
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.show_region_ui=True;space.clip_end=50000;space.clip_start=.1
        space.shading.type='SOLID';space.shading.color_type='OBJECT';space.shading.show_cavity=True;space.shading.cavity_type='BOTH'
        space.overlay.show_floor=False;space.overlay.show_axis_x=False;space.overlay.show_axis_y=False
        region=space.region_3d;region.view_perspective='ORTHO';region.view_rotation=review.camera.rotation_euler.to_quaternion()
        region.view_distance=10000;region.view_location=Vector((0,0,-700))+region.view_rotation@Vector((1100,0,0))
        area.tag_redraw()
for obj in bpy.context.selected_objects:obj.select_set(False)
result={'file':bpy.data.filepath,'scene':bpy.context.scene.name,'panel_registered':hasattr(bpy.types,'MIDDLE_PT_controls')}
