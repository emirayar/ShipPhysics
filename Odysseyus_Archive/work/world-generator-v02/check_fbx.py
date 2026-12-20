import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent;results=[]
for lod in range(4):
    scene=bpy.data.scenes.new('FBX roundtrip '+str(lod));bpy.context.window.scene=scene
    folder=ROOT/'exports'/'CELL_04_05'/f'LOD{lod}'
    bpy.ops.import_scene.fbx(filepath=str(folder/'terrain.fbx'))
    objects=[o for o in scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
    triangles=sum(len(o.data.polygons) for o in objects)
    placements=json.loads((folder/'placements.json').read_text(encoding='utf8'))['instances']
    missing=sorted({r['asset'] for r in placements if not (ROOT/'exports'/'prototypes'/(r['asset']+'.fbx')).exists()})
    assert len(objects)==3 and not missing
    assert abs(high[0]-low[0]-1000)<.01 and abs(high[1]-low[1]-1000)<.01
    results.append({'lod':lod,'mesh_objects':len(objects),'triangles':triangles,'bounds_metres':[low,high],'missing_prototypes':missing})
(ROOT/'fbx_roundtrip.json').write_text(json.dumps(results,indent=2),encoding='utf8');print('FBX_ROUNDTRIP_PASS',json.dumps(results),flush=True)
