import bpy,json,sys,time,math
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import build_middle as b
def log(*x):print('[FINAL]',*x,flush=True)
g=json.loads((ROOT/'network_graph.json').read_text());scene=bpy.context.scene
sources=bpy.data.collections['MIDDLE / 02 / editable graph sources']
upper=bpy.data.objects['MACRO_SEAFLOOR'];mod=upper.modifiers[-1];ng=mod.node_group
join=next(n for n in ng.nodes if n.type=='JOIN_GEOMETRY')
for n in list(ng.nodes):
 if n.type=='OBJECT_INFO':ng.nodes.remove(n)
for net in g['networks']:
 if net['entrance']:
  cutter=b.entrance_cutter(bpy.data.objects[f'MIDDLE / VOID {net["id"]:02}'],net['entrance'],sources,net['id'])
  info=b.object_info(ng,cutter);b.link(ng,info,'Geometry',join,'Geometry')
mod.show_viewport=True;mod.show_render=True
for o in bpy.data.objects:
 if o.name.startswith('MIDDLE / ROCK '):
  for m in o.modifiers:m.show_viewport=True;m.show_render=True
for fn in ('plan_network.py','build_middle.py','middle_controls.py'):
 old=bpy.data.texts.get(fn)
 if old:bpy.data.texts.remove(old)
 text=bpy.data.texts.load(str(ROOT/fn));text.use_module=fn=='middle_controls.py'

# A second scene exposes positive cavity volumes for topology inspection only.
# The main scene remains the actual solid rock with voids cut out.
old=bpy.data.scenes.get('REVIEW / cavity network inspection')
if old:bpy.data.scenes.remove(old)
review=bpy.data.scenes.new('REVIEW / cavity network inspection');review.world=scene.world
col=bpy.data.collections.new('CAVE REVIEW / positive empty-space volumes');review.collection.children.link(col)
palette=[(.26,.52,.57,1),(.45,.57,.34,1),(.55,.42,.28,1),(.35,.47,.62,1),(.54,.35,.45,1),(.43,.55,.55,1),(.47,.42,.60,1),(.57,.55,.40,1)]
for net in g['networks']:
 src=bpy.data.objects[f'MIDDLE / VOID {net["id"]:02}'];o=src.copy();o.name=f'CAVE REVIEW / network {net["id"]:02}';col.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.color=palette[net['id']%8]
camera=bpy.data.objects['MIDDLE / REVIEW / network section'].copy();camera.data=camera.data.copy();camera.data.ortho_scale=15000;col.objects.link(camera);review.camera=camera
review.render.engine='BLENDER_WORKBENCH';review.display.shading.light='STUDIO';review.display.shading.color_type='OBJECT';review.display.shading.show_shadows=True;review.display.shading.show_cavity=True;review.display.shading.cavity_type='BOTH';review.display.shading.background_type='WORLD';review.world.color=(.035,.045,.055)
review.render.resolution_x=1700;review.render.resolution_y=1150;review.render.resolution_percentage=100
review.render.image_settings.file_format='PNG';review.render.filepath=str(ROOT/'Cave_Network_Overview.png')
log('Rendering network inspection')
bpy.ops.render.render(write_still=True,scene=review.name)

scene.camera=bpy.data.objects['MIDDLE / REVIEW / cavern interior']
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/'Cavern_Interior.png')
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.09,.14,.18,1);bg.inputs['Strength'].default_value=.12
log('Saving full world with reversible entrances')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
log('Rendering real rock interior')
bpy.ops.render.render(write_still=True,scene=scene.name)
scene.camera=bpy.data.objects['MIDDLE / REVIEW / entrance 04'];scene.render.filepath=str(ROOT/'Upper_to_Middle_Entrance.png')
log('Rendering surface entry')
bpy.ops.render.render(write_still=True,scene=scene.name)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
log('DONE')
