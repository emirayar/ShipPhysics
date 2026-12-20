"""One-time source migration: replace finite geographic envelopes with shared fields."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
base=ROOT.parent/'macro-seafloor-v01'/'build_macro.py'
revision=ROOT.parent/'macro-seafloor-v02'/'revise_macro.py'
source=base.read_text(encoding='utf8')
replacement='''def regional():
    from macro_network import geology_network
    f = Field('02 / Shelf and broad sediment basins', REGION_INPUTS,
              [('Relief', F, None), ('Sediment', F, None)])
    u,v,seed=[f.i.outputs[k] for k in ('U','V','Seed')]
    g=geology_network(f,u,v,seed)
    return f.finish(Relief=f.add(-12.,f.mul(g['broad'],33.)),Sediment=0.)


def bedrock():
    from macro_network import geology_network
    f=Field('03 / Connected bedrock massifs and escarpment',REGION_INPUTS,
            [('Relief',F,None),('Bedrock',F,None)])
    g=geology_network(f,*[f.i.outputs[k] for k in ('U','V','Seed')])
    height=f.add(132.,f.mul(g['identity'],-34.))
    return f.finish(Relief=f.mul(g['plateau'],height),Bedrock=g['rock'])


def erosion():
    from macro_network import geology_network
    f=Field('04 / Linked glacial valley and tributary canyons',REGION_INPUTS,
            [('Cut',F,None),('Valley',F,None)])
    g=geology_network(f,*[f.i.outputs[k] for k in ('U','V','Seed')])
    return f.finish(Cut=f.add(f.mul(g['valley'],62.),f.mul(g['canyon'],96.)),Valley=g['valley'])


def trench():
    from macro_network import geology_network
    f=Field('05 / Curved eastern trench and shoulders',REGION_INPUTS,
            [('Relief',F,None),('Trench',F,None)])
    g=geology_network(f,*[f.i.outputs[k] for k in ('U','V','Seed')])
    return f.finish(Relief=f.mul(g['trench'],-65.),Trench=g['trench'])


def deformation():
    f=Field('06 / Localized fold and fracture province',REGION_INPUTS+[('Bedrock',F,0.)],
            [('Relief',F,None)])
    u,v,seed=[f.i.outputs[k] for k in ('U','V','Seed')]
    bend=f.mul(f.op('SINE',f.mul(v,.0011)),160.)
    fold=f.op('SINE',f.mul(f.add(u,bend,f.mul(v,.24)),.011))
    coarse=f.noise(f.vec(u,v),.0038,seed,1.5)
    # Local rock form is used everywhere, with no ellipse/province restriction.
    return f.finish(Relief=f.mul(f.add(f.mul(fold,12.),f.mul(coarse,17.)),f.i.outputs['Bedrock']))


'''
assert 'def regional():' in source and 'def safety():' in source
source=source[:source.index('def regional():')]+replacement+source[source.index('def safety():'):]
base.write_text(source,encoding='utf8')
source=revision.read_text(encoding='utf8')
replacement='''def strengthen():
    from macro_network import geology_network
    ins=[('U',F,0.),('V',F,0.),('Seed',F,0.),('Base Z',F,-230.),('Sediment',F,0.),
         ('Old canyon',F,0.),('Old bedrock',F,0.)]+[(k,F,v) for k,v in CONTROL_DEFAULTS.items() if k!='World Size']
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


'''
# Add the existing global relief control explicitly to the structural interface.
replacement=replacement.replace("('Old canyon',F,0.),('Old bedrock',F,0.)]", "('Old canyon',F,0.),('Old bedrock',F,0.),('Relief strength',F,1.)]")
assert 'def strengthen():' in source and 'def analysis_group():' in source
source=source[:source.index('def strengthen():')]+replacement+source[source.index('def analysis_group():'):]
# Wire the retained master relief control for a fresh V02 pipeline build as well.
old="inputs.update({k:f.i.outputs[k] for k in CONTROL_DEFAULTS if k!='World Size'})"
assert old in source
source=source.replace(old,old+"\n    inputs['Relief strength']=f.i.outputs['Relief strength']")
revision.write_text(source,encoding='utf8')
print('Updated main base and structural generator sources')
