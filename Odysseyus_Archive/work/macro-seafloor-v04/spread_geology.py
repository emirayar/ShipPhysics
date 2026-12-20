"""Upgrade a live/saved V03 to continuous world-wide secondary geology.
Run with V03 open. Keeps its controls except enabling Secondary Strength.
The input snapshot and V03 build scripts remain unchanged.
"""
import bpy, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'macro-seafloor-v03'))
from enrich_secondary import Field, PatchField, F, G, attr, split, clamp, store


def full_coverage_zones(old):
    # Copy the inspected V03 protection logic: retain primary shapes and portals.
    group = old.copy()
    group.name = '12 / Continuous geology coverage and macro protection'
    f = PatchField(group)
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    protection = f.o.inputs['Protection'].links[0].from_socket
    # Regional density varies continuously but can never mask out the geology.
    regional = f.smooth(f.noise(f.vec(u, v), .00085, f.add(seed, 152.), 1.), -.4, .4)
    density = f.mul(f.add(.80, f.mul(regional, .40)),
                    f.add(.65, f.mul(clamp(f, f.i.outputs['Secondary Density'], 0., 1.5), .35)))
    primary = f.op('GREATER_THAN', protection, .9999)
    dramatic = f.op('GREATER_THAN', f.o.inputs['Zone'].links[0].from_socket, 2.5)
    zone = f.mix(f.mix(1., 2., primary), 3., dramatic)
    # Quiet is retained as a compatibility socket, with no quiet exclusion zone.
    for link in list(f.o.inputs['Quiet'].links):
        group.links.remove(link)
    f.finish(Density=density, Zone=zone, Quiet=0.)
    return f


def extension(zones, forms):
    f = Field('14 / World-wide secondary geology - preserved macro',
        [('Geometry', G, None), ('U', F, 0.), ('V', F, 0.), ('Seed', F, 0.),
         ('Secondary Strength', F, 1.), ('Secondary Density', F, 1.), ('Sediment Variation', F, 1.)],
        [('Geometry', G, None)])
    geometry = f.i.outputs['Geometry']
    zoning = f.group(zones, **{k:f.i.outputs[k] for k in ['U','V','Seed','Secondary Density']})
    form = f.group(forms, **{k:f.i.outputs[k] for k in ['U','V','Seed']})
    p = f.node('GeometryNodeInputPosition').outputs[0]
    z = split(f, p)[2]
    protection = zoning.outputs['Protection']
    density = zoning.outputs['Density']
    sediment = f.mul(form.outputs['Sediment'], f.i.outputs['Sediment Variation'])
    raw = f.add(sediment, f.mul(form.outputs['Relief'], density, zoning.outputs['Depth weight']))
    raw = f.mul(raw, f.sub(1., protection), f.i.outputs['Secondary Strength'])
    headroom = f.op('MINIMUM', f.sub(z, -345.), f.sub(-55., z))
    amplitude = f.mul(28., f.smooth(headroom, 0., 30.))
    delta = f.mul(amplitude, f.op('TANH', f.op('DIVIDE', raw, f.op('MAXIMUM', amplitude, .0001))))
    for name, val in [('secondary_source_z_m', z), ('primary_protection', protection),
                      ('secondary_density', density), ('GEOLOGY_ZONE', zoning.outputs['Zone']),
                      ('secondary_delta_m', delta), ('secondary_rock_accent', form.outputs['Rock accent']),
                      ('secondary_side_valley', form.outputs['Side valley'])]:
        geometry = store(f, geometry, name, val)
    moved = f.node('GeometryNodeSetPosition', 'Continuous relief between existing primary formations')
    f.wire(geometry, moved.inputs['Geometry'])
    f.wire(f.vec(0., 0., attr(f, 'secondary_delta_m')), moved.inputs['Offset'])
    geometry = moved.outputs['Geometry']
    import math
    nz = split(f, f.node('GeometryNodeInputNormal').outputs[0])[2]
    slope = f.mul(f.op('ARCCOSINE', clamp(f, nz, -1., 1.)), 180 / math.pi)
    geometry = store(f, geometry, 'surface_slope', slope)
    geometry = store(f, geometry, 'depth_m', f.mul(z, -1.))
    return f.finish(Geometry=geometry)


def main():
    obj = bpy.data.objects['MACRO_SEAFLOOR']
    mod = obj.modifiers['WORLD_GENERATOR']
    master = mod.node_group
    old = next(n for n in master.nodes if n.type == 'GROUP' and
               n.node_tree.name == '14 / Secondary and tertiary geology - preserved macro')
    oldtree = old.node_tree
    # Retain the old graph as an embedded reference, never stack displacements.
    oldtree.use_fake_user = True
    zones = full_coverage_zones(bpy.data.node_groups['12 / Secondary geology zoning and macro protection'])
    forms = PatchField(bpy.data.node_groups['13 / Low ridges hollows and connected side valleys'])
    newtree = extension(zones, forms).g
    links = [(l.from_socket, l.to_socket.name) for s in old.inputs for l in s.links]
    outputs = [(l.from_socket.name, l.to_socket) for s in old.outputs for l in s.links]
    defaults = {s.name:s.default_value for s in old.inputs if hasattr(s, 'default_value')}
    old.node_tree = newtree
    for name, val in defaults.items():
        if hasattr(old.inputs[name], 'default_value'):
            old.inputs[name].default_value = val
    for source, name in links:
        master.links.new(source, old.inputs[name])
    for name, dest in outputs:
        master.links.new(old.outputs[name], dest)
    for s in master.interface.items_tree:
        if s.item_type == 'SOCKET' and s.in_out == 'INPUT':
            if s.name == 'Secondary Strength':
                getattr(mod.properties.inputs, s.identifier).value = 1.
                s.description = 'World-wide secondary relief amplitude; 0 returns the underlying macro terrain'
            elif s.name == 'Secondary Density':
                s.description = 'Continuous regional relief intensity; no empty geological regions, including at 0'
            elif s.name == 'Sediment Variation':
                s.description = 'Low-amplitude sediment undulations under the world-wide geological relief'
    obj['Stage'] = '04 - continuous world-wide geology; existing primary formations preserved'
    obj['density_zones'] = '1 continuous secondary; 2 preserved macro; 3 preserved dramatic; no quiet exclusion class'
    bpy.context.scene['generator_root'] = str(ROOT)
    bpy.context.scene.name = '04 / COMPLETE SEAFLOOR / continuous geological coverage'
    for name in ['spread_geology.py', 'README.md', 'validate_coverage.py']:
        path = ROOT / name
        if path.exists():
            # Keep historic embedded readmes and add a clearly versioned current one.
            textname = 'V04_' + name
            t = bpy.data.texts.get(textname) or bpy.data.texts.new(textname)
            t.clear(); t.write(path.read_text(encoding='utf8'))
    obj.update_tag(); bpy.context.view_layer.update()
    output = ROOT / 'Odysseyus_Macro_Seafloor_v04.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print('FULL_COVERAGE_SAVED', str(output), flush=True)
    return str(output)


if __name__ == '__main__':
    main()
