"""Camera/text-only finalization; no terrain or modifier edits."""
import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
walls=json.loads((ROOT/'opening_walls.json').read_text())
opening=max(walls['openings'],key=lambda x:x['wall_height_max_m'])
cx,cy=opening['centroid_xy_m']
target=Vector((cx,cy,-235.))
cam=bpy.data.objects['REVIEW_03 / exposed transition mouth']
cam.location=target+Vector((650.,-800.,650.))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=43.
scene=bpy.context.scene;overview=bpy.data.objects['REVIEW_01 / true-scale overview']
scene.camera=overview
for name in ['README.md','survey_revision.py','finalize_review.py']:
    t=bpy.data.texts.get(name) or bpy.data.texts.new(name)
    t.clear();t.write((ROOT/name).read_text(encoding='utf8'))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v02.blend'))
scene.camera=cam;scene.render.resolution_x=1700;scene.render.resolution_y=1100
scene.cycles.samples=24
scene.render.filepath=str(ROOT/'Transition_Mouth_Close.png')
bpy.ops.render.render(write_still=True)
print('FINAL_CAMERA_RENDERED',flush=True)
