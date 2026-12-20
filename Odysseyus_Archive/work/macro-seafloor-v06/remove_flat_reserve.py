"""Remove the original reserved-flat-province rule. No new formations.

Use the preserved V04 input snapshot, before the rejected V05 hand-placed shapes.
This patches the live compiled nodes to match the corrected build_macro.py.
"""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parent


def prune_unreachable(group):
    outputs=[n for n in group.nodes if n.type=='GROUP_OUTPUT']
    reachable=set(outputs);stack=list(outputs)
    while stack:
        node=stack.pop()
        for socket in node.inputs:
            for link in socket.links:
                if link.from_node not in reachable:
                    reachable.add(link.from_node);stack.append(link.from_node)
    for node in list(group.nodes):
        if node not in reachable and node.type!='GROUP_INPUT':group.nodes.remove(node)


def main():
    obj=bpy.data.objects['MACRO_SEAFLOOR'];master=obj.modifiers['WORLD_GENERATOR'].node_group
    structural=bpy.data.node_groups['08 / Structural amplification - existing terrain']
    assert not structural.get('southwest_macro_expansion'),'Load the pre-V05 snapshot first'
    # Remove the rejected secondary layer, not just its current strength.
    secondary=[n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('14 /')]
    assert len(secondary)==1
    node=secondary[0];source=node.inputs['Geometry'].links[0].from_socket
    for link in list(node.outputs['Geometry'].links):master.links.new(source,link.to_socket)
    master.nodes.remove(node)
    for socket in list(master.interface.items_tree):
        if socket.item_type=='SOCKET' and socket.in_out=='INPUT' and socket.name in ('Secondary Strength','Secondary Density','Sediment Variation'):
            master.interface.remove(socket)
    for prefix in ('14 /','13 /','12 /'):
        for group in list(bpy.data.node_groups):
            if group.name.startswith(prefix):bpy.data.node_groups.remove(group,do_unlink=True)
    # Field.mix(raw, plain, reserve) expands to raw + (plain-raw)*reserve.
    # Recover raw from the verified first input of the final ADD, then bypass it.
    bound=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('07 /'))
    mix=bound.inputs['Relief'].links[0].from_node
    assert mix.type=='MATH' and mix.operation=='ADD'
    raw=mix.inputs[0].links[0].from_socket
    weighted=mix.inputs[1].links[0].from_node
    region=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('02 /'))
    assert weighted.operation=='MULTIPLY'
    assert any(l.from_socket==region.outputs['Sediment'] for s in weighted.inputs for l in s.links)
    master.links.new(raw,bound.inputs['Relief'])
    regional=region.node_tree;output=next(n for n in regional.nodes if n.type=='GROUP_OUTPUT')
    for link in list(output.inputs['Sediment'].links):regional.links.remove(link)
    output.inputs['Sediment'].default_value=0.
    prune_unreachable(regional);prune_unreachable(master)
    for key in ('Secondary contract','density_zones'):
        if key in obj:del obj[key]
    obj['Stage']='06 - original seeded macro generator with flat reserve removed'
    obj['Reserve rule']='Removed original southwest sediment reserve and raw-to-plain override; no new macro shapes'
    scene=bpy.context.scene;scene.name='06 / MACRO SEAFLOOR / no reserved flat province'
    scene['generator_root']=str(ROOT)
    # Update the embedded original generator too; preserve historical other scripts.
    script=ROOT.parent/'macro-seafloor-v01'/'build_macro.py'
    text=bpy.data.texts.get('build_macro.py') or bpy.data.texts.new('build_macro.py')
    text.clear();text.write(script.read_text(encoding='utf8'))
    for name in ('remove_flat_reserve.py','README.md','validate_reserve_removal.py'):
        path=ROOT/name
        if path.exists():
            text=bpy.data.texts.get('V06_'+name) or bpy.data.texts.new('V06_'+name)
            text.clear();text.write(path.read_text(encoding='utf8'))
    obj.update_tag();bpy.context.view_layer.update()
    path=ROOT/'Odysseyus_Macro_Seafloor_v06.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return str(path)


if __name__=='__main__':print(main(),flush=True)
