import bpy,sys,json
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import plan_network as p
bpy.context.window.scene=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks']
g=p.generate()
for net in g['networks']:
 nid=net['id'];points=bpy.data.objects[f'MIDDLE / Chambers {nid:02}'];curves=bpy.data.objects[f'MIDDLE / Paths {nid:02}']
 points.data.attributes['chamber_axes'].data.foreach_set('vector',np.array([n['axes'] for n in net['nodes']]).ravel())
 points.data.attributes['chamber_rotation'].data.foreach_set('vector',np.array([(.10*np.sin(n['shape_seed']),.13*np.cos(n['shape_seed']),n['rotation']) for n in net['nodes']]).ravel())
 for sp,e in zip(curves.data.splines,net['edges']):
  for point,r in zip(sp.points,e['radii']):point.radius=r
 points.data.update();curves.data.update_tag()
(ROOT/'network_graph.json').write_text(json.dumps(g,indent=2))
for t in bpy.data.texts:
 if t.name=='middle_controls.py':t.use_module=False
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
