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

def _strengthen_kernel():
    ins=[('U',F,0.),('V',F,0.),('Seed',F,0.),('Base Z',F,-230.),('Sediment',F,0.),
         ('Old canyon',F,0.),('Old bedrock',F,0.)]+[(k,F,v) for k,v in CONTROL_DEFAULTS.items() if k!='World Size']
    outs=[(k,F,None) for k in ['Z','Rock','Fault','Activity','Canyon depth','Mouth','Portal province','Sediment','Coverage']]
    f=Field('08K / Original natural geological province',ins,outs)
    u,v,w=[f.i.outputs[k] for k in ('U','V','Seed')]
    ctl=lambda k:f.i.outputs[k]
    base=ctl('Base Z');old_sed=ctl('Sediment')
    vec=f.vec(u,v)
    # 80-450 m tectonic boundary offsets, confined to geological provinces.
    broad=f.noise(vec,.0015,w,1.5)
    uu=f.add(u,f.mul(broad,180.))
    vv=f.add(v,f.mul(f.noise(vec,.0021,f.add(w,71.),1.),105.))
    ne=polygon(f,uu,vv,[(400,-1450),(2270,-1150),(2650,950),(2200,2880),(1100,3170),(230,1670)],85.)
    nw=polygon(f,uu,vv,[(-2540,1710),(-1030,1440),(-520,2120),(-940,2850),(-2200,2680)],65.)
    south=polygon(f,uu,vv,[(-950,-2940),(800,-3440),(2440,-2770),(1800,-2080),(350,-2210),(-900,-2600)],65.)
    north=polygon(f,uu,vv,[(-3620,3400),(-2470,3170),(-1450,4340),(-2000,4750),(-3400,4160)],85.)
    plateau=clamp(f,f.add(ne,nw,south,north))
    sed=f.mul(old_sed,f.sub(1.,f.mul(plateau,.95)))
    density=clamp(f,ctl('Plateau Density'),0.,1.7)
    # Existing height still contributes at every location (no replaced base mesh).
    h=base
    steps=f.add(f.mul(f.smooth(f.add(v,f.mul(u,.19)),100.,160.),28.),
                f.mul(f.smooth(f.sub(u,f.mul(v,.21)),1200.,1250.),-40.))
    h=f.mix(h,f.add(-86.,steps,f.mul(broad,13.)),clamp(f,f.mul(ne,density,.92)))
    h=f.mix(h,f.add(-88.,f.mul(broad,21.)),clamp(f,f.mul(nw,density,.93)))
    h=f.mix(h,f.add(-94.,f.mul(broad,24.)),clamp(f,f.mul(south,density,.95)))
    h=f.mix(h,f.add(-103.,f.mul(broad,24.)),clamp(f,f.mul(north,density,.89)))
    # The original shared valley alignment and its tributaries are retained.
    center=f.add(-250.,f.mul(f.op('SINE',f.add(f.mul(v,.0008),.5)),390.),
                 f.mul(f.noise(f.vec(0.,v),.00125,w,1.),180.))
    width=f.add(1.,f.mul(f.noise(f.vec(0.,v),.0018,f.add(w,8.),1.),.7))
    d=f.mul(f.sub(u,center),width)
    length=f.bell(v,650.,3300.,6)
    broadvalley=f.mul(f.bell(d,0.,730.,4),length,clamp(f,ctl('Valley Density')))
    h=f.mix(h,f.add(-255.,f.mul(broad,8.)),f.mul(broadvalley,.84))
    main=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',d),135.,220.)),length)
    merge=f.smooth(v,300.,2500.)
    left=f.sub(center,f.mul(merge,1700.));right=f.add(center,f.mul(merge,1320.))
    bl=f.mul(f.smooth(v,-50.,700.),f.sub(1.,f.smooth(v,2400.,3500.)))
    lft=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',f.sub(u,left)),85.,160.)),bl)
    rgt=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',f.sub(u,right)),100.,180.)),bl)
    c=clamp(f,f.add(main,lft,rgt))
    before_canyon=h
    h=f.mix(h,f.add(-327.,f.mul(broad,8.)),clamp(f,f.mul(c,ctl('Canyon Density'))))
    # Western glacial valley drains the high shelf into the quiet basin.
    west_center=f.add(-2810.,f.mul(f.op('SINE',f.mul(v,.0008)),480.))
    west_len=f.mul(f.smooth(v,450.,1500.),f.sub(1.,f.smooth(v,3350.,4250.)))
    west=f.mul(f.bell(u,west_center,360.,4),west_len,clamp(f,ctl('Valley Density')))
    h=f.mix(h,-267.,west)
    cdepth=f.op('MAXIMUM',f.sub(before_canyon,h),f.mul(ctl('Old canyon'),120.))
    # Same eastern trench, with alternating broad pull-apart basins and narrow necks.
    tc=f.add(2780.,f.mul(f.op('SINE',f.add(f.mul(v,.00063),.7)),370.),
             f.mul(f.noise(f.vec(0.,v),.001,f.add(w,28.),1.),230.))
    td=f.mul(f.sub(u,tc),f.add(1.,f.mul(f.noise(f.vec(0.,v),.0014,w,1.),.65)))
    tlen=f.bell(v,-100.,3250.,6)
    trench=f.mul(f.sub(1.,f.smooth(f.op('ABSOLUTE',td),175.,310.)),tlen)
    h=f.mix(h,f.add(-340.,f.mul(broad,3.)),clamp(f,f.mul(trench,ctl('Trench Density'))))
    # 1-3 km basins preserve broad floors, bounded by more distinct fault edges.
    basin=f.ellipse(uu,vv,300.,-1740.,1340.,760.,mesa=True)
    h=f.mix(h,-302.,f.mul(basin,.78,clamp(f,ctl('Valley Density'))))
    # Crossing faults and longitudinal fracture belts; no global surface noise.
    f1=f.bell(f.sub(u,f.add(780.,f.mul(v,.30))),0.,105.)
    f2=f.bell(f.sub(v,f.add(520.,f.mul(u,.36))),0.,95.)
    f3=f.bell(td,0.,400.)
    structural_rock=clamp(f,f.add(plateau,ctl('Old bedrock')))
    fault=clamp(f,f.mul(f.add(f.mul(f.add(f1,f2),structural_rock),f.mul(f3,tlen),f.mul(c,.8)),ctl('Fault Influence')))
    cutfault=f.mul(f.op('MAXIMUM',f1,f2),plateau,ctl('Fault Influence'),52.)
    h=f.sub(h,cutfault)
    active=clamp(f,f.add(f.mul(plateau,.6),f.mul(fault,.65),f.mul(trench,.6)))
    rock=clamp(f,f.add(plateau,ctl('Old bedrock'),f.mul(fault,.75),f.mul(c,.8),f.mul(trench,.8)))
    # Meso scale 70-400m: broken ledges and small fault blocks, not decorative rocks.
    meso=f.add(f.mul(f.noise(f.vec(f.add(u,f.mul(v,.28)),f.mul(v,.65)),.0038,f.add(w,23.),1.),35.),
                f.mul(f.noise(vec,.008,f.add(w,85.),1.),9.))
    h=f.add(h,f.mul(meso,rock,ctl('Terrain Roughness'),f.sub(1.,sed)))
    # Three inherited structural locations; the rest of the canyons remain closed.
    den=ctl('Transition Density')
    inv=f.op('DIVIDE',1.,f.op('SQRT',f.op('MAXIMUM',den,.001)))
    def gate(xdist,ycenter,a,b):
        return f.ellipse(f.mul(xdist,inv),f.mul(f.sub(v,ycenter),inv),0.,0.,a,b,mesa=True)
    g1=gate(f.sub(u,center),-1820.,420.,570.)
    g2=gate(f.add(td,65.),-1850.,440.,650.)
    g3=gate(f.sub(u,left),2110.,350.,470.)
    province=clamp(f,f.op('MAXIMUM',g1,f.op('MAXIMUM',g2,g3)))
    on=f.op('GREATER_THAN',den,.01)
    province=f.mul(province,on)
    # Openings cross the canyon-wall breaks, so a visible wall descends to the
    # connection level rather than a token 4m lip at the deepest floor.
    mouth1=gate(f.sub(f.sub(u,center),200.),-1820.,105.,230.)
    mouth2=gate(f.add(td,235.),-1850.,100.,255.)
    mouth3=gate(f.sub(f.sub(u,left),145.),2110.,100.,195.)
    mouth=clamp(f,f.op('MAXIMUM',mouth1,f.op('MAXIMUM',mouth2,mouth3)))
    mouth=f.mul(mouth,on,f.op('GREATER_THAN',ctl('Transition Strength'),.01))
    # Geological sinks around mouths; true downward walls are added in group 11.
    trans_strength=clamp(f,ctl('Transition Strength'),0.,1.8)
    sink=f.mul(province,trans_strength)
    h=f.sub(h,f.mul(sink,20.))
    rock=clamp(f,f.add(rock,sink));fault=clamp(f,f.add(fault,f.mul(sink,.8)))
    active=clamp(f,f.add(active,f.mul(sink,.75)))
    sed=f.mul(sed,f.sub(1.,clamp(f,sink)))
    # Preserve the navigation envelope without flattening terrain by clipping.
    h=clamp(f,h,-345.,-55.)
    ratio=f.op('DIVIDE',ctl('Macro Height'),290.)
    h=f.add(-200.,f.mul(f.add(h,200.),ratio))
    h=clamp(f,h,-345.,-55.)
    return f.finish(Z=h,Rock=rock,Fault=fault,Activity=active,
        **{'Canyon depth':clamp(f,cdepth,0.,300.),'Mouth':mouth,'Portal province':province,'Sediment':sed,
           'Coverage':clamp(f,f.op('MAXIMUM',f.mul(plateau,clamp(f,ctl('Plateau Density'))),
               f.op('MAXIMUM',broadvalley,f.op('MAXIMUM',west,
               f.op('MAXIMUM',f.mul(trench,clamp(f,ctl('Trench Density'))),f.mul(basin,clamp(f,ctl('Valley Density'))))))))})


def strengthen():
    from distribute_macro import distribute
    return distribute(_strengthen_kernel())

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
    remove=f.node('GeometryNodeDeleteGeometry','Only three structural mouths; most canyons are intact')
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
    add_input(gn,'Regional Spread',1.,0.,1.,'Seeded extension of the original natural formations; 0 restores the original')
    inputs['Regional Spread']=f.i.outputs['Regional Spread']
    inputs['WORLD_SEED']=f.i.outputs['WORLD_SEED']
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
    obj['Surface_contract']='Existing v01 surface reworked; three sparse open-bottom collars end at -349m; no caves'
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
