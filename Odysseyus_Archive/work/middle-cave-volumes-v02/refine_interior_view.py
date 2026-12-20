"""Aim the inspection camera through a broad opening and expose the macro walls correctly."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks'];cam=bpy.data.objects['VOLUME V02 / cavern interior']
meta=json.loads((ROOT/'interior_validation.json').read_text());nid=meta['network']
original_scene=bpy.context.window.scene;bpy.context.window.scene=scene
ev=bpy.data.objects[f'MIDDLE / VOID {nid:02}'].evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
bvh=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
def direction(yaw,pitch):return Vector((math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch)))
best=(-1,None)
for i in range(120):
    yaw=i*math.tau/120
    for pitch in (-.24,-.12,0,.12,.24):
        ds=[]
        for a,b in ((0,0),(.075,0),(-.075,0),(0,.055),(0,-.055)):
            p,n,idx,d=bvh.ray_cast(cam.location,direction(yaw+a,pitch+b),5000);ds.append(d or 0)
        score=sorted(ds)[1]+.2*ds[0]
        if score>best[0]:best=(score,direction(yaw,pitch))
ev.to_mesh_clear();cam.rotation_euler=best[1].to_track_quat('-Z','Y').to_euler();cam.data.lens=20
for i,power in enumerate((340000,440000,180000)):bpy.data.objects[f'VOLUME V02 / inspection light {i}'].data.energy=power
scene.view_settings.exposure=-.3;scene.render.filepath=str(ROOT/'Cavern_Interior.png');scene.cycles.samples=32
bpy.ops.render.render(write_still=True,scene=scene.name)
meta['camera_aim']='Broadest visible passage cone from the verified interior camera';meta['view_clearance_score_m']=best[0]
(ROOT/'interior_validation.json').write_text(json.dumps(meta,indent=2))
bpy.context.window.scene=original_scene
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend'))
(ROOT/'interior_refined.done').write_text('complete')
