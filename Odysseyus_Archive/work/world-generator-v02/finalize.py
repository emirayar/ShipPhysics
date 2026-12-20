import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from fields import World,Config
from controls import register
register()
for title in ['Coral Generator / Lower','Plant Generator / Lower']:
    for n in bpy.data.node_groups[title].nodes:
        if n.bl_idname=='FunctionNodeRandomValue' and n.data_type=='FLOAT':n.inputs['Min'].default_value=.6;n.inputs['Max'].default_value=1.7
scene=bpy.data.scenes['02 / LOWER living mineral garden'];bpy.context.window.scene=scene
w=World(Config(**json.loads(scene['neralit_config'])));p=np.array(scene['preview_location']);cp=p+np.array([15,-33,0]);cp[2]=-float(w.floor(cp[0],cp[1]))+14
scene.camera.location=cp;scene.camera.rotation_euler=(Vector(p+np.array([-1,8,1.5]))-scene.camera.location).to_track_quat('-Z','Y').to_euler();scene.camera.data.lens=29
scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.cycles.samples=24
for fn in ['fields.py','kernel.py','library.py','build.py','controls.py']:
    t=bpy.data.texts.get(fn) or bpy.data.texts.new(fn);t.clear();t.write((ROOT/fn).read_text(encoding='utf8'))
t=bpy.data.texts.get('START_HERE.txt') or bpy.data.texts.new('START_HERE.txt');t.clear();t.write('NERALIT WORLD v02\n\nDefault: LOWER living mineral garden.\nSwitch Scene at the top: 00 WORLD / 01 UPPER / 02 LOWER.\nThe full world uses low density previews; detailed habitat scenes show existing assets at visible scale.\n\nText Editor: controls.py -> Alt-P registers the Neralit sidebar.\nUse N > Neralit to adjust habitat density, generate a new seed or export an independent cell.\n\n100 cells, 10 x 10 km, deepest generated surface about 6.04 km.\nHybrid implicit geology cache + Geometry Nodes instancing.\nRead README.md for resolution and export details.\n')
for s in bpy.data.scenes:s['generator_root']=str(ROOT)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.shading.type='MATERIAL';a.spaces.active.clip_end=20000
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Neralit_World_v02.blend'))
bpy.ops.render.render(write_still=True)
print('FINAL_RENDER_COMPLETE',flush=True)
