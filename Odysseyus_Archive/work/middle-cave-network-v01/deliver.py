import bpy,sys,json,runpy,math
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import build_middle as b
bpy.context.window.scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks']
def log(*x):print('[DELIVER]',*x,flush=True)
log('Check current Upper resurvey');s=b.resurvey_upper()
log('Check updated cavity surfaces');runpy.run_path(str(ROOT/'validate_geometry.py'),run_name='__main__')
for o in bpy.data.objects:
 if o.name.startswith('MIDDLE / ROCK ') or o.name=='MACRO_SEAFLOOR':
  for m in o.modifiers:m.show_viewport=True;m.show_render=True
log('Check actual rock and six open mouths');runpy.run_path(str(ROOT/'validate_rock_and_entries.py'),run_name='__main__')
g=json.loads((ROOT/'network_graph.json').read_text());scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks']
deepnet=max(g['networks'],key=lambda net:max(n['diameter'] for n in net['nodes']));cavern=max(deepnet['nodes'],key=lambda n:n['diameter']);q=np.array(cavern['position']);theta=cavern['rotation']
rot=np.array([[math.cos(theta),-math.sin(theta),0],[math.sin(theta),math.cos(theta),0],[0,0,1]]);axes=np.array(cavern['axes'])
cam=bpy.data.objects['MIDDLE / REVIEW / cavern interior'];cam.location=q+rot@(axes*np.array([-.48,-.12,-.10]));target=q+rot@(axes*np.array([.5,.2,-.4]));cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
for fn in ('plan_network.py','build_middle.py','middle_controls.py'):
 old=bpy.data.texts.get(fn)
 if old:bpy.data.texts.remove(old)
 t=bpy.data.texts.load(str(ROOT/fn));t.use_module=False
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.09,.14,.18,1);bg.inputs['Strength'].default_value=.15
scene.world.color=(.035,.045,.055)
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene['Middle QA']='PASS: deterministic graph, all cavity components connected, sampled paths clear, 25 real rock modules, 6 mouths open, original Upper heights unchanged.'
review=bpy.data.scenes['REVIEW / cavity network inspection'];review.camera.data.ortho_scale=11500
scene.camera=cam
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
for sc,cam_name,path in [(review,None,'Cave_Network_Overview.png'),(scene,'MIDDLE / REVIEW / entrance 04','Upper_to_Middle_Entrance.png')]:
 if cam_name:sc.camera=bpy.data.objects[cam_name]
 if path=='Upper_to_Middle_Entrance.png':
  sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True;sc.display.shading.cavity_type='BOTH';sc.display.shading.show_shadows=True
 sc.render.filepath=str(ROOT/path);log('Render',path);bpy.ops.render.render(write_still=True,scene=sc.name)
scene.render.engine='CYCLES'
scene.camera=bpy.data.objects['MIDDLE / REVIEW / entrance 04']
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'));log('DONE')
