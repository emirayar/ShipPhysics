"""Keep the complete original structural formulas and add seeded distribution."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
path=ROOT.parent/'macro-seafloor-v02'/'revise_macro.py'
source=path.read_text(encoding='utf8')
assert 'def _strengthen_kernel' not in source
source=source.replace('def strengthen():','def _strengthen_kernel():',1)
source=source.replace("'Mouth','Portal province','Sediment']]","'Mouth','Portal province','Sediment','Coverage']]",1)
source=source.replace("f=Field('08 / Structural amplification - existing terrain',ins,outs)","f=Field('08K / Original natural geological province',ins,outs)",1)
old="**{'Canyon depth':clamp(f,cdepth,0.,300.),'Mouth':mouth,'Portal province':province,'Sediment':sed})"
assert old in source
new="""**{'Canyon depth':clamp(f,cdepth,0.,300.),'Mouth':mouth,'Portal province':province,'Sediment':sed,
           'Coverage':clamp(f,f.op('MAXIMUM',f.mul(plateau,clamp(f,ctl('Plateau Density'))),
               f.op('MAXIMUM',broadvalley,f.op('MAXIMUM',west,
               f.op('MAXIMUM',f.mul(trench,clamp(f,ctl('Trench Density'))),f.mul(basin,clamp(f,ctl('Valley Density'))))))))})


def strengthen():
    from distribute_macro import distribute
    return distribute(_strengthen_kernel())"""
source=source.replace(old,new,1)
# Fresh source builds expose the same control and shared seed as the live patch.
old="inputs.update({k:f.i.outputs[k] for k in CONTROL_DEFAULTS if k!='World Size'})"
assert old in source
source=source.replace(old,old+"\n    add_input(gn,'Regional Spread',1.,0.,1.,'Seeded extension of the original natural formations; 0 restores the original')\n    inputs['Regional Spread']=f.i.outputs['Regional Spread']\n    inputs['WORLD_SEED']=f.i.outputs['WORLD_SEED']",1)
path.write_text(source,encoding='utf8')
print('Original kernel preserved; seeded distribution wrapper added')
