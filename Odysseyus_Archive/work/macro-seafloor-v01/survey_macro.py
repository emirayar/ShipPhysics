"""Read evaluated terrain and render a closer review camera. No geometry changes."""
import bpy
import numpy as np
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
scene = bpy.context.scene
obj = bpy.data.objects['MACRO_SEAFLOOR']
dep = bpy.context.evaluated_depsgraph_get()
evaluated = obj.evaluated_get(dep)
mesh = evaluated.to_mesh()
verts = np.empty(len(mesh.vertices)*3, dtype=np.float32)
mesh.vertices.foreach_get('co', verts)
verts = verts.reshape(-1, 3)
order = np.lexsort((verts[:, 0], verts[:, 1]))
sx = np.unique(verts[:, 0]); sy = np.unique(verts[:, 1])
z = verts[order, 2].reshape(len(sy), len(sx))
data = {'x':sx, 'y':sy, 'z':z}
stats = {'extent_m':[float(sx[-1]-sx[0]), float(sy[-1]-sy[0])],
         'depth_min_m':float(-z.max()), 'depth_max_m':float(-z.min()),
         'vertices':len(mesh.vertices), 'quads':len(mesh.polygons),
         'sample_spacing_m':float(sx[1]-sx[0])}
for name in ('bedrock', 'sediment_plain', 'canyon', 'trench'):
    val = np.empty(len(mesh.vertices), dtype=np.float32)
    mesh.attributes[name].data.foreach_get('value', val)
    data[name] = val[order].reshape(z.shape)
    stats[name+'_fraction_above_half'] = float(np.mean(val>.5))
np.savez_compressed(ROOT/'survey.npz', **data)
evaluated.to_mesh_clear()
# Camera is placed from the actual evaluated trench, not guessed seed coordinates.
iy = int(np.argmin(np.abs(sy-650.)))
ix = int(np.argmax(data['trench'][iy]))
target = Vector((float(sx[ix]), float(sy[iy]), float(z[iy, ix])+90.))
cam = bpy.data.objects['REVIEW_03 / canyon approach']
cam.name = 'REVIEW_03 / trench and bedrock close view'
cam.location = target + Vector((-1550., -2000., 750.))
cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 40.
stats['close_camera_target_m'] = list(target)
overview = bpy.data.objects['REVIEW_01 / true-scale overview']
scene.camera = overview
for fn in ('build_macro.py', 'reference_analysis_tr.md', 'README.md', 'validate_macro.py', 'survey_macro.py', 'plot_survey.py'):
    path = ROOT/fn
    if path.exists():
        text = bpy.data.texts.get(fn) or bpy.data.texts.new(fn)
        text.clear(); text.write(path.read_text(encoding='utf-8'))
stats['node_groups'] = {g.name:len(g.nodes) for g in bpy.data.node_groups if g.bl_idname=='GeometryNodeTree'}
(ROOT/'survey.json').write_text(json.dumps(stats, indent=2), encoding='utf8')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v01.blend'))
scene.camera = cam
scene.render.resolution_x = 1600; scene.render.resolution_y = 1000
scene.render.filepath = str(ROOT/'Macro_Close_View.png')
bpy.ops.render.render(write_still=True)
print('SURVEY_COMPLETE', json.dumps(stats), flush=True)
