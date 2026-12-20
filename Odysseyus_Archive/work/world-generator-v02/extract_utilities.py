"""One-time extraction of tested numerical/Blender utilities; v02 has no runtime v01 dependency."""
import ast
from pathlib import Path
root=Path(__file__).resolve().parent
source=(root.parent/'world-generator/geology.py').read_text(encoding='utf8');tree=ast.parse(source)
parts=['import numpy as np\nfrom dataclasses import dataclass\n']
for item in tree.body:
    if isinstance(item,ast.Assign):
        parts.append(ast.get_source_segment(source,item))
    elif isinstance(item,ast.FunctionDef) and item.name in ['sat','smooth']:
        parts.append(ast.get_source_segment(source,item))
    elif isinstance(item,ast.ClassDef) and item.name=='Config':
        parts.append('@dataclass\n'+ast.get_source_segment(source,item))
    elif isinstance(item,ast.ClassDef) and item.name=='World':
        methods=[]
        for fn in item.body:
            if isinstance(fn,ast.FunctionDef) and fn.name in ['noise','voronoi','fault','hydro_mask','mesh']:
                methods.append('    '+ast.get_source_segment(source,fn).replace('\n','\n    '))
        # get_source_segment preserves body indent, so normalise using original source lines.
        lines=source.splitlines()
        methods=['\n'.join(lines[fn.lineno-1:fn.end_lineno]) for fn in item.body if isinstance(fn,ast.FunctionDef) and fn.name in ['noise','voronoi','fault','hydro_mask','mesh']]
        parts.append('class World:\n'+'\n\n'.join(methods))
(root/'kernel.py').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
source=(root.parent/'world-generator/build_world.py').read_text(encoding='utf8');tree=ast.parse(source)
names=['collection','node','group','layout','attr','mul','assets','scatter_group','make_nodes','mesh_object','build_cell','camera']
parts=['import bpy,sys,json,math,hashlib\nfrom pathlib import Path\nfrom mathutils import Vector\nimport numpy as np\nfrom kernel import Config,BIOMES\nROOT=Path(__file__).resolve().parent\n']
for item in tree.body:
    if isinstance(item,ast.FunctionDef) and item.name in names:parts.append(ast.get_source_segment(source,item))
(root/'library.py').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
