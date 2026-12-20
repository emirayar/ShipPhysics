"""Extend the existing v01 terrain in place; never create a replacement scene/grid.
Open the v01 .blend with Blender --background, then execute this script.
"""
import bpy, sys, math, json, hashlib, argparse
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
PREVIOUS=ROOT.parent/'macro-seafloor-v01'
sys.path.insert(0,str(PREVIOUS))
from build_macro import Field, F, V, I, G

class PatchField(Field):
    def __init__(self, group):
        self.g=group
        self.i=next(n for n in group.nodes if n.type=='GROUP_INPUT')
        self.o=next(n for n in group.nodes if n.type=='GROUP_OUTPUT')

def attr(f,name):
    n=f.node('GeometryNodeInputNamedAttribute',name);n.data_type='FLOAT'
    n.inputs['Name'].default_value=name
    return n.outputs['Attribute']

def split(f,vector):
    n=f.node('ShaderNodeSeparateXYZ');f.wire(vector,n.inputs[0])
    return [n.outputs[k] for k in ('X','Y','Z')]

def clamp(f,x,low=0.,high=1.):
    return f.op('MINIMUM',f.op('MAXIMUM',x,low),high)

def store(f,geometry,name,value,domain='POINT'):
    n=f.node('GeometryNodeStoreNamedAttribute',name);n.domain=domain;n.data_type='FLOAT'
    n.inputs['Name'].default_value=name;f.wire(geometry,n.inputs['Geometry']);f.wire(value,n.inputs['Value'])
    return n.outputs['Geometry']

def polygon(f,u,v,vertices,edge=70.):
    ds=[]
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        ds.append(f.mul(f.add(f.mul(f.sub(u,a[0]),-dy),f.mul(f.sub(v,a[1]),dx)),1/math.hypot(dx,dy)))
    d=ds[0]
    for other in ds[1:]:d=f.op('MINIMUM',d,other)
    return f.smooth(d,-edge*.45,edge*.55)

CONTROL_DEFAULTS={
 'World Size':10000., 'Macro Height':290., 'Canyon Density':1., 'Valley Density':1.,
 'Trench Density':1., 'Plateau Density':1., 'Terrain Roughness':.65,
 'Fault Influence':1., 'Transition Density':1., 'Transition Depth':349., 'Transition Strength':1.}

def strengthen():
    from macro_network import geology_network
    ins=[('U',F,0.),('V',F,0.),('Seed',F,0.),('Base Z',F,-230.),('Sediment',F,0.),
         ('Old canyon',F,0.),('Old bedrock',F,0.),('Relief strength',F,1.)]+[(k,F,v) for k,v in CONTROL_DEFAULTS.items() if k!='World Size']
    outs=[(k,F,None) for k in ['Z','Rock','Fault','Activity','Canyon depth','Mouth','Portal province','Sediment']]
    f=Field('08 / Structural amplification - existing terrain',ins,outs)
    u,v,w=[f.i.outputs[k] for k in ('U','V','Seed')]
    ctl=lambda k:f.i.outputs[k]
    g=geology_network(f,u,v,w)
    # Whole-world macro field: no named quadrants, fixed centers or length gates.
    pd=clamp(f,ctl('Plateau Density'));vd=clamp(f,ctl('Valley Density'))
    cd=clamp(f,ctl('Canyon Density'));td=clamp(f,ctl('Trench Density'))
    base=f.add(-205.,f.mul(g['broad'],25.))
    h=f.mix(base,g['cap'],f.mul(g['plateau'],pd))
    h=f.mix(h,f.add(-258.,f.mul(g['broad'],8.)),f.mul(g['valley'],vd))
    before_cut=h
    h=f.mix(h,f.add(-327.,f.mul(g['broad'],6.)),f.mul(g['canyon'],cd))
    h=f.mix(h,f.add(-340.,f.mul(g['broad'],3.)),f.mul(g['trench'],td))
    rock=clamp(f,f.add(f.mul(g['plateau'],pd),f.mul(g['canyon'],cd,.8)))
    fault=clamp(f,f.mul(g['valley'],ctl('Fault Influence')))
    h=f.sub(h,f.mul(fault,9.))
    # Retain the original cap roughness style, attached only to major rock blocks.
    meso=f.add(f.mul(f.noise(f.vec(f.add(u,f.mul(v,.28)),f.mul(v,.65)),.0038,f.add(w,23.),1.),35.),
               f.mul(f.noise(f.vec(u,v),.008,f.add(w,85.),1.),9.))
    h=f.add(h,f.mul(meso,g['plateau'],pd,ctl('Terrain Roughness')))
    den=clamp(f,ctl('Transition Density'),0.,2.)
    strength=clamp(f,ctl('Transition Strength'),0.,1.8)
    province=clamp(f,f.mul(g['province'],den))
    mouth=clamp(f,f.mul(g['mouth'],den,f.op('GREATER_THAN',strength,.01)))
    h=f.sub(h,f.mul(province,strength,8.))
    h=f.add(-200.,f.mul(f.add(h,200.),f.op('DIVIDE',ctl('Macro Height'),290.),ctl('Relief strength')))
    h=clamp(f,h,-345.,-55.)
    active=clamp(f,f.add(f.mul(rock,.6),f.mul(fault,.4),f.mul(g['trench'],td,.6)))
    return f.finish(Z=h,Rock=rock,Fault=fault,Activity=active,
        **{'Canyon depth':clamp(f,f.sub(before_cut,h),0.,300.),'Mouth':mouth,'Portal province':province,'Sediment':0.})


def analysis_group():
    f=Field('09 / Measured surface geomorphology',
            [('Geometry',G,None),('Resolution',I,801),('World Size',F,10000.)],
            [('Geometry',G,None)])
    geometry=f.i.outputs['Geometry']
    pos=f.node('GeometryNodeInputPosition').outputs[0];x,y,z=split(f,pos)
    normal=f.node('GeometryNodeInputNormal').outputs[0];nz=split(f,normal)[2]
    slope=f.mul(f.op('ARCCOSINE',clamp(f,nz,-1.,1.)),180/math.pi)
    # Physical 150m sampling, using the regular base grid before holes are cut.
    # Grid indices are sampled using XY nearest lookup so resolution/order is irrelevant.
    neighbours=[]
    for dx,dy in [(150.,0.),(-150.,0.),(0.,150.),(0.,-150.)]:
        nearest=f.node('GeometryNodeSampleNearest','Neighbour 150m away on actual mesh');nearest.domain='POINT'
        f.wire(geometry,nearest.inputs['Geometry'])
        f.wire(f.vec(f.add(x,dx),f.add(y,dy),z),nearest.inputs['Sample Position'])
        sample=f.node('GeometryNodeSampleIndex');sample.data_type='FLOAT';sample.domain='POINT';sample.clamp=True
        f.wire(geometry,sample.inputs['Geometry']);f.wire(z,sample.inputs['Value']);f.wire(nearest.outputs['Index'],sample.inputs['Index'])
        neighbours.append(sample.outputs['Value'])
    avg=f.mul(f.add(*neighbours),.25)
    depression=f.op('MAXIMUM',f.sub(avg,z),0.)
    curvature=f.op('ABSOLUTE',f.mul(f.sub(avg,z),1/22500.))
    for name,val in [('slope',slope),('curvature',curvature),('local_depression',depression)]:
        geometry=store(f,geometry,name,val)
    return f.finish(Geometry=geometry)

def candidate_group():
    f=Field('10 / TRANSITION_CANDIDATE - independent cave input',
            [('Geometry',G,None),('Transition Strength',F,1.)],[('Geometry',G,None)])
    geometry=f.i.outputs['Geometry']
    d=f.smooth(attr(f,'depth_m'),185.,335.)
    s=f.smooth(attr(f,'slope'),7.,65.)
    c=f.smooth(attr(f,'canyon_depth'),25.,175.)
    ft=clamp(f,attr(f,'fault_density'))
    a=clamp(f,attr(f,'geological_activity'))
    cv=f.smooth(attr(f,'curvature'),.00008,.0020)
    rock=clamp(f,attr(f,'rock_exposure'))
    depression=f.smooth(attr(f,'local_depression'),2.,30.)
    # Every requested factor contributes; the structural gate makes candidates rare.
    score=f.add(f.mul(d,.19),f.mul(s,.10),f.mul(c,.15),f.mul(ft,.15),f.mul(a,.11),
                f.mul(cv,.08),f.mul(rock,.13),f.mul(depression,.09))
    candidate=clamp(f,f.mul(attr(f,'portal_province'),score,1.65,f.i.outputs['Transition Strength']))
    candidate=f.mul(candidate,f.sub(1.,clamp(f,attr(f,'sediment_plain'))))
    geometry=store(f,geometry,'TRANSITION_CANDIDATE',candidate)
    return f.finish(Geometry=geometry)

def openings_group():
    f=Field('11 / Rare open fissure mouths - future middle layer',
            [('Geometry',G,None),('World Size',F,10000.),('Transition Depth',F,349.)],
            [('Geometry',G,None)])
    geometry=f.i.outputs['Geometry']
    remove=f.node('GeometryNodeDeleteGeometry','Rare seeded structural mouths; most canyons are intact')
    remove.domain='FACE';remove.mode='ALL'
    f.wire(geometry,remove.inputs['Geometry'])
    selection=f.op('GREATER_THAN',attr(f,'transition_mouth'),.62)
    f.wire(selection,remove.inputs['Selection'])
    geometry=remove.outputs['Geometry']
    pos=f.node('GeometryNodeInputPosition').outputs[0];x,y,z=split(f,pos)
    ed=f.node('GeometryNodeInputMeshEdgeNeighbors')
    boundary=f.op('COMPARE',ed.outputs['Face Count'],1.,.01)
    limit=f.sub(f.mul(f.i.outputs['World Size'],.5),1.)
    interior=f.mul(f.op('LESS_THAN',f.op('ABSOLUTE',x),limit),f.op('LESS_THAN',f.op('ABSOLUTE',y),limit))
    extr=f.node('GeometryNodeExtrudeMesh','Open-bottom vertical collars, no tunnels or caves');extr.mode='EDGES'
    f.wire(geometry,extr.inputs['Mesh']);f.wire(f.mul(boundary,interior),extr.inputs['Selection'])
    extr.inputs['Offset Scale'].default_value=1.
    bottom=f.mul(clamp(f,f.i.outputs['Transition Depth'],346.,350.),-1.)
    f.wire(f.vec(0.,0.,f.sub(bottom,z)),extr.inputs['Offset'])
    geometry=extr.outputs['Mesh']
    # Extrude offsets are evaluated on edges. Snap only the new bottom ring
    # explicitly so varying rim elevations cannot skew the termination plane.
    snap=f.node('GeometryNodeSetPosition','Exact future middle-layer connection elevation')
    f.wire(geometry,snap.inputs['Geometry']);f.wire(extr.outputs['Top'],snap.inputs['Selection'])
    f.wire(f.vec(x,y,bottom),snap.inputs['Position'])
    geometry=snap.outputs['Geometry']
    geometry=store(f,geometry,'transition_wall',extr.outputs['Side'],'FACE')
    geometry=store(f,geometry,'depth_m',f.mul(z,-1.))
    shade=f.node('GeometryNodeSetShadeSmooth');shade.domain='FACE'
    f.wire(geometry,shade.inputs['Geometry']);shade.inputs['Shade Smooth'].default_value=False
    f.wire(extr.outputs['Side'],shade.inputs['Selection'])
    return f.finish(Geometry=shade.outputs['Geometry'])

def add_input(group,name,default,minimum,maximum,description):
    s=group.interface.new_socket(name=name,in_out='INPUT',socket_type=F)
    s.default_value=default;s.min_value=minimum;s.max_value=maximum;s.description=description
    return s

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--render',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    obj=bpy.data.objects.get('MACRO_SEAFLOOR')
    assert obj and bpy.data.filepath, 'Must open the EXISTING v01 blend; never factory-startup'
    assert 'Macro_Seafloor_v01' in Path(bpy.data.filepath).stem, 'Use the preserved v01 as the revision base'
    source=Path(bpy.data.filepath)
    source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    gn=obj.modifiers['WORLD_GENERATOR'].node_group; f=PatchField(gn)
    original_nodes=[n.name for n in gn.nodes]; original_groups=[g.name for g in bpy.data.node_groups]
    old_output=f.o.inputs['Geometry'].links[0].from_socket
    coords=next(n for n in gn.nodes if n.type=='GROUP' and n.node_tree.name.startswith('01 /'))
    grid=next(n for n in gn.nodes if n.bl_idname=='GeometryNodeMeshGrid')
    # Extend the original interface and retain all existing nodes and connections.
    ranges={'World Size':(4000.,20000.),'Macro Height':(80.,290.),'Transition Depth':(346.,350.),
            'Terrain Roughness':(0.,1.5)}
    for name,default in CONTROL_DEFAULTS.items():
        lo,hi=ranges.get(name,(0.,2.))
        add_input(gn,name,default,lo,hi,'Live '+name+'; 50m navigation clearance retained')
    for name in ['Size X','Size Y']:f.wire(f.i.outputs['World Size'],grid.inputs[name])
    # Scaling changes extent while keeping regional proportions and shared seed.
    cg=PatchField(coords.node_tree)
    add_input(cg.g,'World Size',10000.,4000.,20000.,'Normalize shared geology to world extent')
    pnode=next(n for n in cg.g.nodes if n.bl_idname=='GeometryNodeInputPosition')
    outgoing=list(pnode.outputs[0].links)
    scale=cg.node('ShaderNodeVectorMath');scale.operation='SCALE'
    cg.wire(pnode.outputs[0],scale.inputs[0]);cg.wire(cg.op('DIVIDE',10000.,cg.i.outputs['World Size']),scale.inputs['Scale'])
    for link in outgoing:cg.wire(scale.outputs['Vector'],link.to_socket)
    f.wire(f.i.outputs['World Size'],coords.inputs['World Size'])
    # Density controls modify the retained v01 fields as well as the extension.
    for prefix,output,control in [('03 /','Relief','Plateau Density'),('04 /','Cut','Canyon Density'),
                                   ('05 /','Relief','Trench Density'),('06 /','Relief','Fault Influence')]:
        node=next(n for n in gn.nodes if n.type=='GROUP' and n.node_tree.name.startswith(prefix))
        links=list(node.outputs[output].links)
        weighted=f.mul(node.outputs[output],f.i.outputs[control])
        for link in links:f.wire(weighted,link.to_socket)
    structural=strengthen(); measured=analysis_group(); candidate=candidate_group(); mouths=openings_group()
    pos=f.node('GeometryNodeInputPosition').outputs[0];z=split(f,pos)[2]
    inputs={k:coords.outputs[k] for k in ('U','V','Seed')}
    inputs.update({'Base Z':z,'Sediment':attr(f,'sediment_plain'),'Old canyon':attr(f,'canyon'),'Old bedrock':attr(f,'bedrock')})
    inputs.update({k:f.i.outputs[k] for k in CONTROL_DEFAULTS if k!='World Size'})
    inputs['Relief strength']=f.i.outputs['Relief strength']
    shape=f.group(structural,**inputs)
    moved=f.node('GeometryNodeSetPosition','Rework existing terrain vertices - no replacement grid')
    f.wire(old_output,moved.inputs['Geometry']);f.wire(f.vec(0.,0.,f.sub(shape.outputs['Z'],z)),moved.inputs['Offset'])
    geometry=moved.outputs['Geometry']
    for name,value in [('rock_exposure',shape.outputs['Rock']),('bedrock',shape.outputs['Rock']),
                       ('fault_density',shape.outputs['Fault']),('geological_activity',shape.outputs['Activity']),
                       ('canyon_depth',shape.outputs['Canyon depth']),('portal_province',shape.outputs['Portal province']),
                       ('transition_mouth',shape.outputs['Mouth']),('sediment_plain',shape.outputs['Sediment']),
                       ('depth_m',f.mul(z,-1.))]:geometry=store(f,geometry,name,value)
    geom=f.group(measured,Geometry=geometry,Resolution=f.i.outputs['Resolution'],**{'World Size':f.i.outputs['World Size']})
    candidates=f.group(candidate,Geometry=geom.outputs['Geometry'],**{'Transition Strength':f.i.outputs['Transition Strength']})
    openmesh=f.group(mouths,Geometry=candidates.outputs['Geometry'],**{'World Size':f.i.outputs['World Size'],'Transition Depth':f.i.outputs['Transition Depth']})
    f.finish(Geometry=openmesh.outputs['Geometry'])
    mod=obj.modifiers['WORLD_GENERATOR']
    for s in gn.interface.items_tree:
        if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.name in CONTROL_DEFAULTS:
            getattr(mod.properties.inputs,s.identifier).value=CONTROL_DEFAULTS[s.name]
    # Preserve monochrome geological materials; stronger rock/sediment separation.
    mat=bpy.data.materials.get('Macro geology / sediment and exposed cold bedrock')
    ramp=next(n for n in mat.node_tree.nodes if n.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(.31,.39,.405,1.)
    ramp.color_ramp.elements[1].color=(.075,.115,.145,1.)
    scene=bpy.context.scene;scene.name='02 / STRUCTURAL SEAFLOOR / upper layer and transition mouths'
    scene['generator_root']=str(ROOT)
    obj['Stage']='02 - strengthened existing macro terrain and rare transition mouths'
    obj['SOURCE_V01_SHA256']=source_hash
    obj['Surface_contract']='Continuous macro surface; rare seeded open-bottom collars end at -349m; no caves'
    obj['TRANSITION_CANDIDATE']='FLOAT POINT named attribute, 0..1; independent 8-factor cave candidate field'
    bpy.context.view_layer.update()
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview']
    scene.render.resolution_x=1900;scene.render.resolution_y=1450
    scene.cycles.samples=32
    scene.camera.data.ortho_scale=14500.
    for name in ['revise_macro.py','validate_revision.py','plot_revision.py']:
        p=ROOT/name
        if p.exists():
            t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(p.read_text(encoding='utf8'))
    provenance={'source':str(source),'source_sha256':source_hash,'same_object_name':obj.name,
                'same_host_mesh_name':obj.data.name,'original_master_nodes':original_nodes,
                'original_master_nodes_retained':all(n in gn.nodes for n in original_nodes),
                'original_groups_retained':all(n in bpy.data.node_groups for n in original_groups),
                'new_groups':[g.name for g in bpy.data.node_groups if g.name not in original_groups],
                'source_unchanged':hashlib.sha256(source.read_bytes()).hexdigest()==source_hash}
    (ROOT/'provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v02.blend'))
    print('REVISION_SAVED',json.dumps(provenance),flush=True)
    if args.render:
        scene.render.filepath=str(ROOT/'Macro_Overview_v02.png');bpy.ops.render.render(write_still=True)
        print('OVERVIEW_RENDERED',flush=True)

if __name__=='__main__':main()
