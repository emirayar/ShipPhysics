"""Spread the original geological province field without changing its morphology.

The original kernel remains intact. Seeded rotations, offsets and anisotropic
scale produce additional provinces, composited only outside its primary geology.
No cells, repeated tiles, scatter meshes or secondary surface texture are used.
"""
import math,bpy
from revise_macro import Field,PatchField,F,I,clamp


def distribute(kernel):
    inputs=[(s.name,s.socket_type,s.default_value) for s in kernel.g.interface.items_tree
            if s.item_type=='SOCKET' and s.in_out=='INPUT']
    inputs += [('WORLD_SEED',I,849231),('Regional Spread',F,1.),('Relief strength',F,1.)]
    outputs=[(s.name,s.socket_type,None) for s in kernel.g.interface.items_tree
             if s.item_type=='SOCKET' and s.in_out=='OUTPUT']
    f=Field('08 / Structural amplification - existing terrain',inputs,outputs)
    args={name:f.i.outputs[name] for name,_,_ in inputs if name not in ('WORLD_SEED','Regional Spread','Relief strength')}
    original=f.group(kernel,**args)
    original.label='Original natural terrain, unchanged geological formulas'
    h=original.outputs['Z']
    rock=original.outputs['Rock'];fault=original.outputs['Fault'];activity=original.outputs['Activity']
    canyon=original.outputs['Canyon depth']
    # Keep strong original shapes and all transition provinces exactly intact.
    protection=f.op('MAXIMUM',f.smooth(rock,.12,.48),f.smooth(canyon,12.,48.))
    protection=f.op('MAXIMUM',protection,f.op('GREATER_THAN',original.outputs['Portal province'],.00001))
    available=f.mul(f.sub(1.,protection),clamp(f,f.i.outputs['Regional Spread']))
    u,v,w=[f.i.outputs[k] for k in ('U','V','Seed')]

    def random(low,high,identifier):
        node=f.node('FunctionNodeRandomValue','One deterministic parameter per province')
        node.data_type='FLOAT';node.inputs['Min'].default_value=low;node.inputs['Max'].default_value=high
        index=f.node('FunctionNodeInputInt');index.integer=identifier
        f.wire(index.outputs[0],node.inputs['ID']);f.wire(f.i.outputs['WORLD_SEED'],node.inputs['Seed'])
        return node.outputs['Value']

    for idx in range(2):
        # Angularly separated coverage avoids two provinces landing on the same
        # side. Seed jitters the placement; neither province targets a quadrant.
        angle=random((idx+1)*2*math.pi/3-.52,(idx+1)*2*math.pi/3+.52,801+idx*23)
        cosine,sine=f.op('COSINE',angle),f.op('SINE',angle)
        a=f.add(f.mul(f.add(f.mul(u,cosine),f.mul(v,sine)),random(.78,1.08,802+idx*23)),random(-950.,350.,803+idx*23))
        b=f.add(f.mul(f.sub(f.mul(v,cosine),f.mul(u,sine)),random(.78,1.13,804+idx*23)),random(-850.,850.,805+idx*23))
        local={'U':a,'V':b,'Seed':f.add(w,random(53.,853.,806+idx*23))}
        # Re-evaluate the full original base geology at the transformed location,
        # including its broad massifs and shoulders, not just the cliff polygons.
        def original_group(prefix,**values):
            group=next(g for g in bpy.data.node_groups if g.name.startswith(prefix))
            return f.group(PatchField(group),**values)
        region=original_group('02 /',**local)
        bedrock=original_group('03 /',**local)
        valleys=original_group('04 /',**local)
        trenches=original_group('05 /',**local)
        folds=original_group('06 /',**local,Bedrock=bedrock.outputs['Bedrock'])
        raw=f.add(region.outputs['Relief'],f.mul(bedrock.outputs['Relief'],f.i.outputs['Plateau Density']),
                  f.mul(valleys.outputs['Cut'],f.i.outputs['Canyon Density'],-1.),
                  f.mul(trenches.outputs['Relief'],f.i.outputs['Trench Density']),
                  f.mul(folds.outputs['Relief'],f.i.outputs['Fault Influence']))
        bounds=original_group('07 /',Relief=raw,**{'Relief strength':f.i.outputs['Relief strength']})
        args2=dict(args)
        args2.update(local)
        args2.update({'Base Z':bounds.outputs['Z'],'Old canyon':valleys.outputs['Valley'],
                      'Old bedrock':bedrock.outputs['Bedrock'],'Sediment':0.,
                      'Transition Density':0.,'Transition Strength':0.})
        province=f.group(kernel,**args2)
        province.label='Seeded original province '+str(idx+1)
        support=f.op('MAXIMUM',province.outputs['Coverage'],
                     f.smooth(bedrock.outputs['Bedrock'],.04,.45))
        weight=f.mul(available,support)
        h=f.mix(h,province.outputs['Z'],weight)
        rock=f.op('MAXIMUM',rock,f.mul(province.outputs['Rock'],weight))
        fault=f.op('MAXIMUM',fault,f.mul(province.outputs['Fault'],weight))
        activity=f.op('MAXIMUM',activity,f.mul(province.outputs['Activity'],weight))
        canyon=f.op('MAXIMUM',canyon,f.mul(province.outputs['Canyon depth'],weight))
    return f.finish(Z=h,Rock=rock,Fault=fault,Activity=activity,
        **{'Canyon depth':canyon,'Mouth':original.outputs['Mouth'],
           'Portal province':original.outputs['Portal province'],'Sediment':0.,
           'Coverage':original.outputs['Coverage']})
