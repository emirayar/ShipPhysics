"""Remove secondary geology and extend primary landforms into the southwest.
Run on the saved/live V04. Changes the existing structural field before analysis.
"""
import bpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v02'))
from revise_macro import PatchField, F, split, clamp, polygon, store, add_input


def expand_primary(group):
    f=PatchField(group)
    original={s.name:s.links[0].from_socket for s in f.o.inputs if s.is_linked}
    ctl=lambda k:f.i.outputs[k]
    # World-space southwest is the lower left of the user's inspected top view.
    # Normalize with World Size, and use the shared seed for edge deformation.
    x,y,_=split(f,f.node('GeometryNodeInputPosition').outputs[0])
    scale=f.op('DIVIDE',10000.,ctl('World Size'))
    x,y=f.mul(x,scale),f.mul(y,scale)
    w=ctl('Seed');vec=f.vec(x,y)
    broad=f.noise(vec,.00095,f.add(w,602.),1.)
    xx=f.add(x,f.mul(broad,130.))
    yy=f.add(y,f.mul(f.noise(vec,.0011,f.add(w,643.),1.),115.))
    west=polygon(f,xx,yy,[(-4750,-4030),(-3820,-4490),(-2820,-3860),(-2870,-2480),(-3450,-1560),(-4610,-2020)],125.)
    upper=polygon(f,xx,yy,[(-3580,-1860),(-2510,-2440),(-1270,-1610),(-1290,-180),(-2180,890),(-3700,290)],110.)
    south=polygon(f,xx,yy,[(-2990,-4480),(-1660,-4680),(-750,-3610),(-1120,-2580),(-2330,-2730)],125.)
    plateau=clamp(f,f.add(west,upper,south))
    h=original['Z']
    pd=clamp(f,ctl('Plateau Density'))
    # Kilometre-scale tablelands, with only broad cap tilt; no secondary texture.
    cap=f.add(f.mul(broad,9.),f.mul(y,.003))
    h=f.mix(h,f.add(-105.,cap),f.mul(west,pd))
    bench=f.mul(f.smooth(f.add(xx,f.mul(yy,.28)),-2780.,-2700.),30.)
    h=f.mix(h,f.add(-125.,cap,bench),f.mul(upper,pd))
    h=f.mix(h,f.add(-108.,f.mul(broad,12.)),f.mul(south,pd))
    # A long, bending western valley and a transverse outlet to the main basin.
    center=f.add(-3390.,f.mul(f.op('SINE',f.add(f.mul(yy,.0009),.4)),400.),f.mul(broad,80.))
    d=f.sub(xx,center)
    length=f.mul(f.smooth(yy,-4840.,-4390.),f.sub(1.,f.smooth(yy,430.,1050.)))
    valley=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',d),310.,560.)),length)
    outlet_y=f.add(-2080.,f.mul(f.add(xx,2850.),.23),f.mul(f.op('SINE',f.mul(xx,.0016)),140.))
    od=f.sub(yy,outlet_y)
    outlet_length=f.mul(f.smooth(xx,-4220.,-3650.),f.sub(1.,f.smooth(xx,-1160.,-720.)))
    outlet=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',od),255.,460.)),outlet_length)
    valley=f.op('MAXIMUM',valley,outlet)
    vd=clamp(f,ctl('Valley Density'))
    h=f.mix(h,f.add(-266.,f.mul(broad,7.)),f.mul(valley,vd))
    before_cut=h
    narrow=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',d),105.,185.)),length)
    branch=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',od),85.,160.)),outlet_length)
    canyon=f.op('MAXIMUM',narrow,branch)
    h=f.mix(h,f.add(-328.,f.mul(broad,5.)),f.mul(canyon,clamp(f,ctl('Canyon Density'))))
    basin=f.ellipse(xx,yy,-2240.,-2310.,760.,460.,mesa=True)
    h=f.mix(h,f.add(-304.,f.mul(broad,5.)),f.mul(basin,vd))
    # Do not alter the original central/eastern primary structures or portals.
    protected=f.op('MAXIMUM',f.smooth(original['Rock'],.18,.5),
                   f.smooth(original['Canyon depth'],18.,55.))
    protected=f.op('MAXIMUM',protected,f.op('GREATER_THAN',original['Portal province'],.00001))
    extent=f.mul(f.sub(1.,f.smooth(x,-1350.,-700.)),f.sub(1.,f.smooth(y,900.,1350.)))
    mask=f.mul(f.sub(1.,protected),extent)
    active=clamp(f,f.add(f.mul(plateau,pd),f.mul(valley,vd),f.mul(basin,vd)))
    # Macro Height controls the added formations as well as the inherited field.
    ratio=f.op('DIVIDE',ctl('Macro Height'),290.)
    z=f.add(original['Z'],f.mul(f.sub(h,original['Z']),ratio,mask))
    z=clamp(f,z,-345.,-55.)
    coverage=f.mul(active,mask)
    rock=clamp(f,f.add(original['Rock'],f.mul(coverage,.9)))
    depth=f.op('MAXIMUM',original['Canyon depth'],f.mul(f.op('MAXIMUM',f.sub(before_cut,h),0.),mask))
    # Keep existing mouths and portal provinces; downstream measurements refresh.
    f.finish(Z=z,Rock=rock,Activity=clamp(f,f.add(original['Activity'],f.mul(coverage,.7))),
             Sediment=f.mul(original['Sediment'],f.sub(1.,coverage)),
             **{'Canyon depth':depth,'Macro expansion':coverage})


def match_primary_caps(group):
    """Use the existing primary rock roughness only on the new high tablelands."""
    f=PatchField(group)
    z=f.o.inputs['Z'].links[0].from_socket
    coverage=f.o.inputs['Macro expansion'].links[0].from_socket
    x,y,_=split(f,f.node('GeometryNodeInputPosition').outputs[0])
    scale=f.op('DIVIDE',10000.,f.i.outputs['World Size'])
    x,y=f.mul(x,scale),f.mul(y,scale)
    seed=f.i.outputs['Seed']
    # Same macro rock cap treatment as V02; no global secondary system.
    rock=f.add(f.mul(f.noise(f.vec(f.add(x,f.mul(y,.28)),f.mul(y,.65)),.0038,f.add(seed,23.),1.),35.),
               f.mul(f.noise(f.vec(x,y),.008,f.add(seed,85.),1.),9.))
    cap=f.mul(coverage,f.smooth(z,-205.,-145.),f.i.outputs['Terrain Roughness'])
    f.finish(Z=clamp(f,f.add(z,f.mul(rock,cap)),-345.,-55.))


def main():
    obj=bpy.data.objects['MACRO_SEAFLOOR'];mod=obj.modifiers['WORLD_GENERATOR'];master=mod.node_group
    secondary=[n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('14 /')]
    assert len(secondary)==1,'Expected V03/V04 secondary layer'
    node=secondary[0];base=node.inputs['Geometry'].links[0].from_socket
    destinations=[l.to_socket for l in node.outputs['Geometry'].links]
    for target in destinations:master.links.new(base,target)
    master.nodes.remove(node)
    for socket in list(master.interface.items_tree):
        if socket.item_type=='SOCKET' and socket.in_out=='INPUT' and socket.name in ('Secondary Strength','Secondary Density','Sediment Variation'):
            master.interface.remove(socket)
    # Explicitly remove the rejected system from this version, including copies.
    for prefix in ('14 /','13 /','12 /'):
        for group in list(bpy.data.node_groups):
            if group.name.startswith(prefix):bpy.data.node_groups.remove(group,do_unlink=True)
    structural=bpy.data.node_groups['08 / Structural amplification - existing terrain']
    assert not structural.get('southwest_macro_expansion')
    add_input(structural,'World Size',10000.,4000.,20000.,'World-space macro expansion extent')
    structural.interface.new_socket(name='Macro expansion',in_out='OUTPUT',socket_type=F)
    shape=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree==structural)
    f=PatchField(master)
    f.wire(f.i.outputs['World Size'],shape.inputs['World Size'])
    expand_primary(structural);match_primary_caps(structural);structural['southwest_macro_expansion']=True
    measured=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('09 /'))
    incoming=measured.inputs['Geometry'].links[0].from_socket
    geo=store(f,incoming,'macro_expansion',shape.outputs['Macro expansion'])
    f.wire(geo,measured.inputs['Geometry'])
    for key in ('Secondary contract','density_zones'):
        if key in obj:del obj[key]
    obj['Stage']='05 - primary southwest plateaus, valley, canyon and basin; no secondary layer'
    obj['Macro extension']='Kilometre-scale primary landforms in the lower-left southwest; original central structures retained'
    scene=bpy.context.scene;scene.name='05 / MACRO SEAFLOOR / southwest primary formations'
    scene['generator_root']=str(ROOT)
    for name in ('expand_macro.py','README.md','validate_macro_expansion.py'):
        path=ROOT/name
        if path.exists():
            t=bpy.data.texts.get('V05_'+name) or bpy.data.texts.new('V05_'+name)
            t.clear();t.write(path.read_text(encoding='utf8'))
    obj.update_tag();bpy.context.view_layer.update()
    output=ROOT/'Odysseyus_Macro_Seafloor_v05.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    return str(output)


if __name__=='__main__':print(main(),flush=True)
