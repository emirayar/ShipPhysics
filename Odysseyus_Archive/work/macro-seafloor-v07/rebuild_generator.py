"""Recompile original macro groups from the revised main generator sources."""
import bpy,sys,importlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v01'))
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v02'))
import build_macro,revise_macro,macro_network
importlib.reload(build_macro);importlib.reload(macro_network);importlib.reload(revise_macro)


def main():
    obj=bpy.data.objects['MACRO_SEAFLOOR'];mod=obj.modifiers['WORLD_GENERATOR'];master=mod.node_group
    controls={s.name:getattr(mod.properties.inputs,s.identifier).value for s in master.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
    assert not any(s.startswith('Secondary') for s in controls)
    versions=[('02 /',build_macro.regional),('03 /',build_macro.bedrock),
              ('04 /',build_macro.erosion),('05 /',build_macro.trench),
              ('06 /',build_macro.deformation),('08 /',revise_macro.strengthen)]
    changes=[]
    for prefix,factory in versions:
        node=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith(prefix))
        old=node.node_tree;name=old.name
        incoming=[(link.from_socket,s.name) for s in node.inputs for link in s.links]
        outgoing=[(s.name,link.to_socket) for s in node.outputs for link in s.links]
        defaults={s.name:s.default_value for s in node.inputs if hasattr(s,'default_value')}
        new=factory().g
        node.node_tree=new
        for key,value in defaults.items():
            if key in node.inputs and hasattr(node.inputs[key],'default_value'):node.inputs[key].default_value=value
        for source,key in incoming:master.links.new(source,node.inputs[key])
        for key,dest in outgoing:master.links.new(node.outputs[key],dest)
        if prefix=='08 /':
            inp=next(n for n in master.nodes if n.type=='GROUP_INPUT')
            master.links.new(inp.outputs['Relief strength'],node.inputs['Relief strength'])
        assert old.users==0,(name,old.users)
        bpy.data.node_groups.remove(old);new.name=name
        changes.append(name)
    obj['Stage']='07 - global seeded primary geology; no geographically reserved empty region'
    obj['Distribution']='Seeded domain-warped macro network across all XY; no fixed centers or finite canyon gates'
    obj['Surface_contract']='Continuous macro surface; rare seeded open-bottom collars end at -349m when enabled; no caves'
    if 'Reserve rule' in obj:del obj['Reserve rule']
    for group in bpy.data.node_groups:
        if group.name.startswith('11 /'):
            for node in group.nodes:
                if node.bl_idname=='GeometryNodeDeleteGeometry':node.label='Rare seeded structural mouths; most canyons are intact'
    scene=bpy.context.scene;scene.name='07 / MACRO SEAFLOOR / world-wide seeded geology'
    scene['generator_root']=str(ROOT)
    files=[ROOT.parent/'macro-seafloor-v01'/'build_macro.py',ROOT.parent/'macro-seafloor-v01'/'macro_network.py',ROOT.parent/'macro-seafloor-v02'/'revise_macro.py']
    files += [ROOT/n for n in ('README.md','rebuild_generator.py','validate_distribution.py')]
    for path in files:
        if path.exists():
            name=path.name if path.parent!=ROOT else 'V07_'+path.name
            text=bpy.data.texts.get(name) or bpy.data.texts.new(name)
            text.clear();text.write(path.read_text(encoding='utf8'))
    obj.update_tag();bpy.context.view_layer.update()
    after={s.name:getattr(mod.properties.inputs,s.identifier).value for s in master.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
    assert controls==after
    (ROOT/'source_changes.json').write_text(json.dumps({'rebuilt_groups':changes,'preserved_controls':after},indent=2),encoding='utf8')
    output=ROOT/'Odysseyus_Macro_Seafloor_v07.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    return str(output)


if __name__=='__main__':print(main(),flush=True)
