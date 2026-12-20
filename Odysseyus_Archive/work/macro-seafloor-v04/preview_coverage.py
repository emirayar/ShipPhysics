"""Render the saved evaluated terrain with the existing overview camera."""
import bpy
from pathlib import Path
root=Path(__file__).resolve().parent
scene=bpy.context.scene
scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview']
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1600;scene.render.resolution_y=1200
scene.render.resolution_percentage=100
sh=scene.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl'
sh.color_type='SINGLE';sh.single_color=(.34,.47,.49)
sh.show_cavity=True;sh.cavity_type='BOTH'
sh.curvature_ridge_factor=1.3;sh.curvature_valley_factor=1.1
sh.show_shadows=True;sh.show_specular_highlight=True
sh.background_type='WORLD';scene.world.color=(.055,.065,.075)
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(root/'Macro_Overview_v04.png')
bpy.ops.render.render(write_still=True)
