import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import build_middle as b
for obj in bpy.data.objects:
 if obj.name.startswith('MIDDLE / ROCK '):
  for m in obj.modifiers:m.show_viewport=False;m.show_render=False
for obj in bpy.data.objects:
 if not obj.name.startswith('MIDDLE / VOID '):continue
 g=obj.modifiers[0].node_group
 tube=g.nodes['Variable radius paths'];r=b.node(g,'GeometryNodeInputRadius','Authored passage radius');b.link(g,r,'Radius',tube,'Scale')
 old=g.nodes['Sparse volume per network'];voxel=old.inputs['Voxel Size'].default_value
 source=old.inputs['Mesh'].links[0].from_socket;g.nodes.remove(old)
 old=g.nodes['Connected traversable cavity'];target=old.outputs['Mesh'].links[0].to_socket;g.nodes.remove(old)
 v=b.node(g,'GeometryNodeMeshToSDFGrid','Sparse volume per network');v.inputs['Voxel Size'].default_value=voxel;v.inputs['Band Width'].default_value=3
 s=b.node(g,'GeometryNodeGridToMesh','Connected traversable cavity');s.inputs['Threshold'].default_value=0;s.inputs['Adaptivity'].default_value=.05
 g.links.new(source,v.inputs['Mesh']);g.links.new(v.outputs[0],s.inputs['Grid']);g.links.new(s.outputs[0],target)
for fn in ('build_middle.py','middle_controls.py'):
 old=bpy.data.texts.get(fn)
 if old:bpy.data.texts.remove(old)
 t=bpy.data.texts.load(str(ROOT/fn));t.use_module=fn=='middle_controls.py'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
