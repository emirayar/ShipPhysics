"""Build V08 from the natural snapshot without modifying the original file."""
import bpy,sys,importlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v02'))
import revise_macro
importlib.reload(revise_macro)


def main():
    obj=bpy.data.objects['MACRO_SEAFLOOR'];mod=obj.modifiers['WORLD_GENERATOR'];master=mod.node_group
    node=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('08 /'))
    old=node.node_tree;name=old.name
    inputs=[(link.from_socket,s.name) for s in node.inputs for link in s.links]
    outputs=[(s.name,link.to_socket) for s in node.outputs for link in s.links]
    defaults={s.name:s.default_value for s in node.inputs if hasattr(s,'default_value')}
    new=revise_macro.strengthen().g
    node.node_tree=new
    for key,value in defaults.items():node.inputs[key].default_value=value
    for source,key in inputs:master.links.new(source,node.inputs[key])
    for key,dest in outputs:master.links.new(node.outputs[key],dest)
    group_input=next(n for n in master.nodes if n.type=='GROUP_INPUT')
    revise_macro.add_input(master,'Regional Spread',1.,0.,1.,'Original natural province distribution; 0 restores V06')
    for key in ('WORLD_SEED','Regional Spread','Relief strength'):master.links.new(group_input.outputs[key],node.inputs[key])
    socket=next(s for s in master.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.name=='Regional Spread')
    getattr(mod.properties.inputs,socket.identifier).value=1.
    assert old.users==0
    bpy.data.node_groups.remove(old);new.name=name
    obj['Stage']='08 - seeded extension using the unchanged natural province formulas'
    obj['Distribution']='Original primary geology preserved; original province types expanded with seed-dependent transforms'
    scene=bpy.context.scene;scene.name='08 / NATURAL SEAFLOOR / seeded province spread';scene['generator_root']=str(ROOT)
    for path in [ROOT.parent/'macro-seafloor-v02'/'revise_macro.py',ROOT.parent/'macro-seafloor-v02'/'distribute_macro.py']+[ROOT/x for x in ['README.md','build_natural_spread.py','validate_natural_spread.py']]:
        if path.exists():
            text=bpy.data.texts.get(path.name) or bpy.data.texts.new(path.name);text.clear();text.write(path.read_text(encoding='utf8'))
    obj.update_tag();bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v08.blend'))
    print('NATURAL_SPREAD_SAVED',flush=True)


if __name__=='__main__':main()
