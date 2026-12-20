"""Add secondary geology to the existing v02 output; preserve macro/topology.
Run with the saved existing-terrain snapshot open, never factory-startup.
"""
import bpy,sys,math,json,hashlib,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v02'))
from revise_macro import Field,PatchField,F,V,I,G,attr,split,clamp,store,add_input

def maximum(f,*xs):
    out=xs[0]
    for x in xs[1:]:out=f.op('MAXIMUM',out,x)
    return out

def regional_density():
    f=Field('12 / Secondary geology zoning and macro protection',
        [('U',F,0.),('V',F,0.),('Seed',F,0.),('Secondary Density',F,1.)],
        [(k,F,None) for k in ['Protection','Density','Zone','Quiet','Depth weight']])
    u,v,w=[f.i.outputs[k] for k in ['U','V','Seed']]
    rock=attr(f,'rock_exposure');canyon=attr(f,'canyon_depth');fault=attr(f,'fault_density')
    slope=attr(f,'slope');portal=attr(f,'portal_province');depth=attr(f,'depth_m')
    protect=maximum(f,f.smooth(rock,.2,.5),f.smooth(canyon,15.,40.),
                    f.smooth(fault,.12,.25),f.smooth(slope,12.,22.),
                    f.op('GREATER_THAN',portal,.00001),f.op('GREATER_THAN',depth,344.99),
                    f.op('LESS_THAN',depth,55.01))
    # Existing high-relief geology defines the two preserved classes.
    primary=f.op('GREATER_THAN',protect,.9999)
    protect=maximum(f,protect,primary)
    dramatic=maximum(f,f.op('GREATER_THAN',slope,32.),f.op('GREATER_THAN',canyon,110.),
                     f.op('GREATER_THAN',portal,.01))
    dramatic=f.mul(primary,dramatic)
    # Regional patches are about 0.8-2km, not a world-wide uniform texture.
    qfield=f.noise(f.vec(u,v),.00085,f.add(w,152.),1.)
    qfield=f.add(qfield,f.mul(attr(f,'sediment_plain'),-.045))
    threshold=f.add(-.0846562,f.mul(f.sub(1.,f.i.outputs['Secondary Density']),.18))
    quiet=f.sub(1.,f.smooth(f.sub(qfield,threshold),-.065,.065))
    secondary=f.sub(1.,quiet)
    zone=f.mix(f.op('GREATER_THAN',secondary,.5),2.,primary)
    zone=f.mix(zone,3.,dramatic)
    # Depth modifies amplitude continuously; never moves entire regions into bands.
    dw=f.add(.5,f.mul(f.smooth(depth,90.,245.),.5))
    return f.finish(Protection=protect,Density=secondary,Zone=zone,Quiet=quiet,**{'Depth weight':dw})

def formation_fields():
    f=Field('13 / Low ridges hollows and connected side valleys',
        [('U',F,0.),('V',F,0.),('Seed',F,0.)],
        [(k,F,None) for k in ['Relief','Sediment','Rock accent','Side valley']])
    u,v,w=[f.i.outputs[k] for k in ['U','V','Seed']]
    pos=f.vec(u,v)
    warp=f.noise(pos,.0022,w,1.)
    a=f.add(u,f.mul(v,.22),f.mul(warp,180.))
    b=f.add(v,f.mul(f.noise(pos,.0018,f.add(w,44.),1.),130.))
    # Streamlined low rock ridges, 80-350m across and up to 0.5-1km long.
    stretched=f.vec(f.mul(a,.63),f.mul(b,1.55))
    nv=f.noise(stretched,.0038,f.add(w,131.),0.)
    ridge=f.op('POWER',f.sub(1.,clamp(f,f.mul(f.op('ABSOLUTE',nv),1.4))),2.)
    ridgemask=f.smooth(f.noise(pos,.0012,f.add(w,68.),1.),-.17,.13)
    ridge=f.mul(ridge,ridgemask)
    # Lens-like rock clusters are part of the same terrain, with no scatter assets.
    cells=f.node('ShaderNodeTexVoronoi','Elongated bedrock lenses in the sediment')
    cells.voronoi_dimensions='3D';cells.feature='F1';cells.distance='EUCLIDEAN'
    f.wire(f.vec(f.add(f.mul(a,.8),f.mul(w,10.)),f.mul(b,1.1)),cells.inputs['Vector'])
    cells.inputs['Scale'].default_value=.0038;cells.inputs['Randomness'].default_value=.87
    lens=f.sub(1.,f.smooth(cells.outputs['Distance'],.13,.55))
    lensmask=f.smooth(f.noise(pos,.0015,f.add(w,331.),1.),-.10,.17)
    lenses=f.mul(lens,lensmask)
    # Sediment hollows/scours, typically 100-450m, disconnected outside channels.
    n2=f.noise(f.vec(f.mul(a,1.2),f.mul(b,.75)),.0042,f.add(w,89.),1.)
    hollow=f.op('POWER',f.smooth(n2,-.14,.4),2.)
    patches=f.noise(pos,.00135,f.add(w,25.),1.)
    broadlow=f.mul(patches,11.)
    # Short secondary channels connect toward the old canyon margins.
    cfield=attr(f,'canyon_depth')
    near=f.mul(f.smooth(cfield,.1,7.),f.sub(1.,f.smooth(cfield,18.,45.)))
    fiss=f.sub(1.,f.smooth(f.op('ABSOLUTE',f.noise(f.vec(f.mul(a,.55),b),.0055,f.add(w,256.),1.)),.015,.11))
    segment=f.smooth(f.noise(pos,.0021,f.add(w,11.),1.),-.05,.2)
    side=f.mul(fiss,segment,near)
    raw=f.add(f.mul(ridge,17.),f.mul(lenses,19.),f.mul(hollow,-10.),broadlow,f.mul(side,-12.),-2.5)
    # Quiet plains still have small continuous sediment undulations, no micro noise.
    sediment=f.add(f.mul(f.noise(f.vec(f.mul(a,.85),f.mul(b,1.25)),.0055,f.add(w,411.),1.),3.2),
                   f.mul(f.noise(pos,.0016,f.add(w,17.),1.),1.8))
    return f.finish(Relief=raw,Sediment=sediment,**{'Rock accent':clamp(f,f.add(ridge,lenses)),'Side valley':side})

def extension(zones,forms):
    f=Field('14 / Secondary and tertiary geology - preserved macro',
        [('Geometry',G,None),('U',F,0.),('V',F,0.),('Seed',F,0.),
         ('Secondary Strength',F,1.),('Secondary Density',F,1.),('Sediment Variation',F,1.)],
        [('Geometry',G,None)])
    geometry=f.i.outputs['Geometry']
    znode=f.group(zones,**{k:f.i.outputs[k] for k in ['U','V','Seed','Secondary Density']})
    form=f.group(forms,**{k:f.i.outputs[k] for k in ['U','V','Seed']})
    p=f.node('GeometryNodeInputPosition').outputs[0];z=split(f,p)[2]
    protection=znode.outputs['Protection'];density=znode.outputs['Density']
    # Do not blend a low-detail class with the full ridge amplitude. A continuous
    # density ramp is deliberately delayed until the secondary class is reached.
    formweight=f.smooth(density,.5,.85)
    sediment=f.mul(form.outputs['Sediment'],f.i.outputs['Sediment Variation'])
    raw=f.add(sediment,f.mul(form.outputs['Relief'],formweight,znode.outputs['Depth weight']))
    raw=f.mul(raw,f.sub(1.,protection),f.i.outputs['Secondary Strength'])
    # Existing envelope and extrema retained: shrink variation smoothly near limits.
    headroom=f.op('MINIMUM',f.sub(z,-345.),f.sub(-55.,z))
    amplitude=f.mul(28.,f.smooth(headroom,0.,30.))
    delta=f.mul(amplitude,f.op('TANH',f.op('DIVIDE',raw,f.op('MAXIMUM',amplitude,.0001))))
    for name,val in [('secondary_source_z_m',z),('primary_protection',protection),
                     ('secondary_density',density),('GEOLOGY_ZONE',znode.outputs['Zone']),
                     ('secondary_delta_m',delta),('secondary_rock_accent',form.outputs['Rock accent']),
                     ('secondary_side_valley',form.outputs['Side valley'])]:
        geometry=store(f,geometry,name,val)
    # Stored source fields prevent position being reevaluated after Set Position.
    moved=f.node('GeometryNodeSetPosition','Only add bounded relief outside protected macro geology')
    f.wire(geometry,moved.inputs['Geometry']);f.wire(f.vec(0.,0.,attr(f,'secondary_delta_m')),moved.inputs['Offset'])
    geometry=moved.outputs['Geometry']
    normal=f.node('GeometryNodeInputNormal').outputs[0];nz=split(f,normal)[2]
    surface_slope=f.mul(f.op('ARCCOSINE',clamp(f,nz,-1.,1.)),180/math.pi)
    geometry=store(f,geometry,'surface_slope',surface_slope)
    geometry=store(f,geometry,'depth_m',f.mul(z,-1.))
    return f.finish(Geometry=geometry)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--render',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    obj=bpy.data.objects['MACRO_SEAFLOOR']
    assert bpy.data.filepath and not any(g.name.startswith('14 /') for g in bpy.data.node_groups)
    source=Path(bpy.data.filepath);h=hashlib.sha256(source.read_bytes()).hexdigest()
    gn=obj.modifiers['WORLD_GENERATOR'].node_group;f=PatchField(gn)
    oldnodes=[n.name for n in gn.nodes];oldgroups=[g.name for g in bpy.data.node_groups]
    oldgeo=f.o.inputs['Geometry'].links[0].from_socket
    coords=next(n for n in gn.nodes if n.type=='GROUP' and n.node_tree.name.startswith('01 /'))
    for name,maximum_,description in [
        ('Secondary Strength',1.5,'0 returns exact existing V02 terrain; affects all newly added relief'),
        ('Secondary Density',1.5,'Controls broad quiet/secondary region balance, no object scattering'),
        ('Sediment Variation',1.5,'Low-amplitude 100-700m sediment waves in quiet areas')]:
        add_input(gn,name,1.,0.,maximum_,description)
    zones=regional_density();forms=formation_fields();extra=extension(zones,forms)
    new=f.group(extra,Geometry=oldgeo,**{k:coords.outputs[k] for k in ['U','V','Seed']},
                **{k:f.i.outputs[k] for k in ['Secondary Strength','Secondary Density','Sediment Variation']})
    f.finish(Geometry=new.outputs['Geometry'])
    mod=obj.modifiers['WORLD_GENERATOR']
    for s in gn.interface.items_tree:
        if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.name in ['Secondary Strength','Secondary Density','Sediment Variation']:
            getattr(mod.properties.inputs,s.identifier).value=1.
    scene=bpy.context.scene;scene.name='03 / COMPLETE SEAFLOOR / secondary and tertiary geology'
    scene['generator_root']=str(ROOT);obj['Stage']='03 - secondary enrichment; all V02 macro and open transitions retained'
    obj['Secondary contract']='Same topology and XY. Protected primary vertices exact; new relief bounded to original 55..345m surface.'
    obj['density_zones']='0 quiet sediment; 1 secondary; 2 preserved macro; 3 preserved dramatic'
    scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview']
    scene.cycles.samples=24;scene.render.resolution_x=1900;scene.render.resolution_y=1450
    bpy.context.view_layer.update()
    proof={'input_snapshot':str(source),'input_sha256':h,'original_master_nodes_retained':all(n in gn.nodes for n in oldnodes),
       'original_node_groups_retained':all(n in bpy.data.node_groups for n in oldgroups),'original_node_count':len(oldnodes),
       'new_groups':[g.name for g in bpy.data.node_groups if g.name not in oldgroups],
       'same_object':obj.name,'same_mesh_datablock':obj.data.name,'source_unchanged':hashlib.sha256(source.read_bytes()).hexdigest()==h}
    (ROOT/'provenance.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
    for name in ['enrich_secondary.py','validate_secondary.py','plot_secondary.py','README.md']:
        path=ROOT/name
        if path.exists():
            t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(path.read_text(encoding='utf8'))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v03.blend'))
    print('SECONDARY_SAVED',json.dumps(proof),flush=True)
    if args.render:
        scene.render.filepath=str(ROOT/'Macro_Overview_v03.png');bpy.ops.render.render(write_still=True)
        print('OVERVIEW_RENDERED',flush=True)

if __name__=='__main__':main()
