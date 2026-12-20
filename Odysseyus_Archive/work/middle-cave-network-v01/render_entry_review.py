import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks'];s.camera=bpy.data.objects['MIDDLE / REVIEW / entrance 04']
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL'
s.display.shading.show_cavity=True;s.display.shading.cavity_type='BOTH';s.display.shading.show_shadows=True
s.display.shading.background_type='WORLD';s.world.color=(.035,.045,.055)
s.render.resolution_x=1200;s.render.resolution_y=1000;s.render.resolution_percentage=100
s.render.filepath=str(ROOT/'Upper_to_Middle_Entrance.png');bpy.ops.render.render(write_still=True,scene=s.name)
