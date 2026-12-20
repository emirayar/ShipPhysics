"""Stage 01: live Geometry Nodes macro geology. Blender 5.2, factory-startup.
No source assets are imported. One continuous open seabed surface, metres.
"""
import bpy
import math
import json
import sys
import argparse
from pathlib import Path
from mathutils import Vector, Quaternion

ROOT = Path(__file__).resolve().parent


class Field:
    def __init__(self, name, inputs, outputs):
        self.g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        for direction, sockets in [('INPUT', inputs), ('OUTPUT', outputs)]:
            for nm, typ, default in sockets:
                s = self.g.interface.new_socket(name=nm, in_out=direction, socket_type=typ)
                if default is not None:
                    s.default_value = default
        self.i = self.node('NodeGroupInput')
        self.o = self.node('NodeGroupOutput')

    def node(self, typ, label=''):
        n = self.g.nodes.new(typ)
        n.label = label
        return n

    def wire(self, v, socket):
        if isinstance(v, bpy.types.NodeSocket):
            self.g.links.new(v, socket)
        else:
            socket.default_value = v

    def op(self, operation, *args):
        n = self.node('ShaderNodeMath')
        n.operation = operation
        for v, s in zip(args, n.inputs):
            self.wire(v, s)
        return n.outputs[0]

    def add(self, *args):
        a = args[0]
        for b in args[1:]:
            a = self.op('ADD', a, b)
        return a

    def mul(self, *args):
        a = args[0]
        for b in args[1:]:
            a = self.op('MULTIPLY', a, b)
        return a

    def sub(self, a, b):
        return self.op('SUBTRACT', a, b)

    def smooth(self, x, lo, hi):
        n = self.node('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHERSTEP'
        n.clamp = True
        for nm, v in [('Value', x), ('From Min', lo), ('From Max', hi), ('To Min', 0.), ('To Max', 1.)]:
            self.wire(v, n.inputs[nm])
        return n.outputs['Result']

    def mix(self, a, b, weight):
        return self.add(a, self.mul(self.sub(b, a), weight))

    def bell(self, x, cx, width, power=2):
        q = self.mul(self.sub(x, cx), 1. / width)
        q = self.op('POWER', self.op('ABSOLUTE', q), power)
        return self.op('EXPONENT', self.mul(q, -1.))

    def ellipse(self, u, v, cx, cy, a, b, mesa=False):
        q = self.add(self.op('POWER', self.mul(self.sub(u, cx), 1/a), 2.),
                     self.op('POWER', self.mul(self.sub(v, cy), 1/b), 2.))
        if mesa:
            return self.sub(1., self.smooth(q, .35, 1.35))
        return self.op('EXPONENT', self.mul(q, -1.))

    def vec(self, x, y, z=0.):
        n = self.node('ShaderNodeCombineXYZ')
        for val, s in zip((x, y, z), n.inputs):
            self.wire(val, s)
        return n.outputs[0]

    def noise(self, vector, scale, seed, detail=2.):
        n = self.node('ShaderNodeTexNoise', 'Only broad deformation, no micro-detail')
        n.noise_dimensions = '4D'
        self.wire(vector, n.inputs['Vector'])
        self.wire(seed, n.inputs['W'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = .5
        return self.sub(self.mul(n.outputs['Fac'], 2.), 1.)

    def group(self, sub, **inputs):
        n = self.node('GeometryNodeGroup')
        n.node_tree = sub.g
        for nm, value in inputs.items():
            self.wire(value, n.inputs[nm])
        return n

    def finish(self, **outputs):
        for nm, value in outputs.items():
            self.wire(value, self.o.inputs[nm])
        # Dependency columns make every functional subgroup readable.
        depths = {}
        def depth(n, active=None):
            if n in depths:
                return depths[n]
            active = set() if active is None else active
            if n in active:
                return 0
            active.add(n)
            parents = [l.from_node for inp in n.inputs for l in inp.links]
            d = 1 + max((depth(p, active.copy()) for p in parents), default=-1)
            depths[n] = d
            return d
        rows = {}
        for n in self.g.nodes:
            d = depth(n)
            row = rows.get(d, 0)
            n.location = (d * 235, -row * 205)
            n.width = 200
            rows[d] = row + 1
        return self


F = 'NodeSocketFloat'
V = 'NodeSocketVector'
I = 'NodeSocketInt'
G = 'NodeSocketGeometry'
REGION_INPUTS = [('U', F, 0.), ('V', F, 0.), ('Seed', F, 0.)]


def coordinates():
    f = Field('01 / Seed and regional coordinates', [('WORLD_SEED', I, 849231)],
              [('U', F, None), ('V', F, None), ('Seed', F, None)])
    seed = f.i.outputs['WORLD_SEED']
    def random(minimum, maximum, idx):
        n = f.node('FunctionNodeRandomValue', 'Stable global seed parameter')
        n.data_type = 'FLOAT'
        n.inputs['Min'].default_value = minimum
        n.inputs['Max'].default_value = maximum
        # ID has an implicit per-point field. Connect a constant explicitly;
        # assigning only its default would still use each vertex index.
        constant = f.node('FunctionNodeInputInt', 'Global parameter ID, same at every vertex')
        constant.integer = idx
        f.wire(constant.outputs[0], n.inputs['ID'])
        f.wire(seed, n.inputs['Seed'])
        return n.outputs['Value']
    angle = random(-.52, .22, 11)
    offsetx = random(-500., 500., 21)
    offsety = random(-420., 420., 37)
    w = random(0., 1000., 81)
    pos = f.node('GeometryNodeInputPosition')
    split = f.node('ShaderNodeSeparateXYZ')
    f.wire(pos.outputs[0], split.inputs[0])
    x, y = split.outputs['X'], split.outputs['Y']
    c, s = f.op('COSINE', angle), f.op('SINE', angle)
    u = f.add(f.mul(x, c), f.mul(y, s), offsetx)
    v = f.add(f.mul(x, f.mul(s, -1.)), f.mul(y, c), offsety)
    vec = f.vec(u, v)
    # The same kilometre-scale deformation bends faults, valleys and massifs.
    u = f.add(u, f.mul(f.noise(vec, .00062, w), 520.))
    v = f.add(v, f.mul(f.noise(vec, .00048, f.add(w, 17.)), 310.))
    return f.finish(U=u, V=v, Seed=w)


def regional():
    f = Field('02 / Shelf and broad sediment basins', REGION_INPUTS,
              [('Relief', F, None), ('Sediment', F, None)])
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    broad = f.noise(f.vec(u, v), .0003, seed, 1.)
    # An asymmetric shelf break runs along the northern continental margin.
    boundary = f.add(2250., f.mul(f.op('SINE', f.mul(u, .00065)), 350.))
    shelf = f.smooth(f.sub(v, boundary), -360., 280.)
    basin = f.ellipse(u, v, 450., -1700., 1650., 1250.)
    deep = f.ellipse(u, v, 3300., -2600., 1150., 1850.)
    relief = f.add(-19., f.mul(broad, 7.), f.mul(shelf, 86.),
                   f.mul(basin, -67.), f.mul(deep, -39.))
    reserve = f.ellipse(u, v, -2700., -1600., 2550., 3050., mesa=True)
    return f.finish(Relief=relief, Sediment=reserve)


def bedrock():
    f = Field('03 / Connected bedrock massifs and escarpment', REGION_INPUTS,
              [('Relief', F, None), ('Bedrock', F, None)])
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    core = f.ellipse(u, v, 1750., 1200., 1350., 1800.)
    mesa = f.ellipse(u, v, 1250., 2100., 860., 650., mesa=True)
    spur = f.ellipse(u, v, -1300., 2350., 1200., 550., mesa=True)
    south = f.ellipse(u, v, 2400., -2600., 620., 1050., mesa=True)
    # Aligned tectonic scarp: narrow ramp, kilometre-long hanging wall.
    fault_x = f.add(400., f.mul(f.op('SINE', f.mul(v, .00075)), 230.))
    side = f.smooth(f.sub(u, fault_x), -35., 60.)
    hanging = f.mul(side, f.bell(u, 750., 900., 4), f.bell(v, 650., 2300., 4))
    mask = f.op('MINIMUM', f.add(core, spur, south, hanging), 1.)
    relief = f.add(f.mul(core, 115.), f.mul(mesa, 130.), f.mul(spur, 103.),
                   f.mul(south, 102.), f.mul(hanging, 59.))
    return f.finish(Relief=relief, Bedrock=mask)


def erosion():
    f = Field('04 / Linked glacial valley and tributary canyons', REGION_INPUTS,
              [('Cut', F, None), ('Valley', F, None)])
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    center = f.add(-250., f.mul(f.op('SINE', f.add(f.mul(v, .0008), .5)), 390.))
    center = f.add(center, f.mul(f.noise(f.vec(0., v), .00125, seed, 1.), 180.))
    width_variation = f.add(1., f.mul(f.noise(f.vec(0., v), .0018, f.add(seed, 8.), 1.), .7))
    distance = f.mul(f.sub(u, center), width_variation)
    length = f.bell(v, 650., 3300., 6)
    broad_valley = f.mul(f.bell(distance, 0., 560.), length)
    narrow = f.mul(f.bell(distance, 0., 100., 4), length)
    # Tributary branches converge onto the parent valley toward the south.
    merge = f.smooth(v, 300., 2500.)
    left_center = f.sub(center, f.mul(merge, 1700.))
    right_center = f.add(center, f.mul(merge, 1320.))
    branch_length = f.mul(f.smooth(v, -50., 700.), f.sub(1., f.smooth(v, 2400., 3500.)))
    left = f.mul(f.bell(u, left_center, 115., 4), branch_length)
    right = f.mul(f.bell(u, right_center, 145., 4), branch_length)
    cut = f.add(f.mul(broad_valley, 62.), f.mul(narrow, 71.), f.mul(left, 76.), f.mul(right, 87.))
    return f.finish(Cut=cut, Valley=f.op('MINIMUM', f.add(broad_valley, left, right), 1.))


def trench():
    f = Field('05 / Curved eastern trench and shoulders', REGION_INPUTS,
              [('Relief', F, None), ('Trench', F, None)])
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    center = f.add(2780., f.mul(f.op('SINE', f.add(f.mul(v, .00063), .7)), 370.))
    center = f.add(center, f.mul(f.noise(f.vec(0., v), .001, f.add(seed, 28.), 1.), 230.))
    d = f.mul(f.sub(u, center), f.add(1., f.mul(f.noise(f.vec(0., v), .0014, seed, 1.), .65)))
    length = f.bell(v, -100., 3250., 6)
    floor = f.mul(f.bell(d, 0., 172., 4), length)
    walls = f.mul(f.bell(d, 0., 390.), length)
    shoulder = f.mul(f.bell(d, -620., 420.), length)
    r = f.add(f.mul(floor, -150.), f.mul(walls, -82.), f.mul(shoulder, 29.))
    return f.finish(Relief=r, Trench=f.op('MAXIMUM', floor, walls))


def deformation():
    f = Field('06 / Localized fold and fracture province', REGION_INPUTS + [('Bedrock', F, 0.)],
              [('Relief', F, None)])
    u, v, seed = [f.i.outputs[k] for k in ('U', 'V', 'Seed')]
    province = f.ellipse(u, v, 1600., 950., 1850., 2300.)
    bend = f.mul(f.op('SINE', f.mul(v, .0011)), 160.)
    fold = f.op('SINE', f.mul(f.add(u, bend, f.mul(v, .24)), .011))
    coarse = f.noise(f.vec(u, v), .0038, seed, 1.5)
    localized = f.mul(f.i.outputs['Bedrock'], province)
    return f.finish(Relief=f.mul(f.add(f.mul(fold, 12.), f.mul(coarse, 17.)), localized))


def safety():
    f = Field('07 / Final depth envelope - 50m shipping clearance',
              [('Relief', F, 0.), ('Relief strength', F, 1.)], [('Z', F, None)])
    r = f.mul(f.i.outputs['Relief'], f.i.outputs['Relief strength'], 1/130.)
    # Smooth saturation avoids clipping large regions into flat plateaus.
    z = f.add(-200., f.mul(f.op('TANH', r), 145.))
    return f.finish(Z=z)


def geology_material():
    m = bpy.data.materials.new('Macro geology / sediment and exposed cold bedrock')
    m.diffuse_color = (.22, .32, .36, 1.)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bs = n.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = .9
    attr = n.new('ShaderNodeAttribute'); attr.attribute_name = 'bedrock'
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.30, .39, .40, 1.)
    ramp.color_ramp.elements[1].color = (.095, .155, .18, 1.)
    l.new(attr.outputs['Fac'], ramp.inputs[0]); l.new(ramp.outputs[0], bs.inputs['Base Color'])
    return m


def master(mat):
    coords, reg, rock, valley, rift, folds, bounds = coordinates(), regional(), bedrock(), erosion(), trench(), deformation(), safety()
    f = Field('WORLD_GENERATOR', [('WORLD_SEED', I, 849231), ('Resolution', I, 801),
                                 ('Relief strength', F, 1.)], [('Geometry', G, None)])
    f.g.is_modifier = True
    for s in f.g.interface.items_tree:
        if s.item_type != 'SOCKET' or s.in_out != 'INPUT':
            continue
        if s.name == 'WORLD_SEED':
            s.min_value = 0; s.max_value = 2147483647
            s.description = 'Live deterministic macro terrain seed: changes global orientation, position and deformation'
        if s.name == 'Resolution':
            s.min_value = 101; s.max_value = 1201
            s.description = 'Vertices per side: 501 = 20m; 801 = 12.5m; 1001 = 10m sampling'
        if s.name == 'Relief strength':
            s.min_value = .1; s.max_value = 1.5
            s.description = 'Geological relief; final shipping clearance is always enforced'
    c = f.group(coords, WORLD_SEED=f.i.outputs['WORLD_SEED'])
    ins = {k: c.outputs[k] for k in ('U', 'V', 'Seed')}
    rg = f.group(reg, **ins); rk = f.group(rock, **ins)
    vl = f.group(valley, **ins); tr = f.group(rift, **ins)
    df = f.group(folds, **ins, Bedrock=rk.outputs['Bedrock'])
    raw = f.add(rg.outputs['Relief'], rk.outputs['Relief'], f.mul(vl.outputs['Cut'], -1.), tr.outputs['Relief'], df.outputs['Relief'])
    # A contiguous quiet province remains quiet even when seed changes.
    plain = f.add(-30., f.mul(f.noise(f.vec(ins['U'], ins['V']), .00065, ins['Seed'], 1.), 3.))
    raw = f.mix(raw, plain, rg.outputs['Sediment'])
    bound = f.group(bounds, Relief=raw, **{'Relief strength':f.i.outputs['Relief strength']})
    grid = f.node('GeometryNodeMeshGrid', '10,000 m x 10,000 m continuous seabed')
    grid.inputs['Size X'].default_value = 10000.
    grid.inputs['Size Y'].default_value = 10000.
    for nm in ('Vertices X', 'Vertices Y'):
        f.wire(f.i.outputs['Resolution'], grid.inputs[nm])
    position = f.node('GeometryNodeSetPosition')
    f.wire(grid.outputs['Mesh'], position.inputs['Geometry'])
    f.wire(f.vec(0., 0., bound.outputs['Z']), position.inputs['Offset'])
    geometry = position.outputs['Geometry']
    for name, value in [('bedrock', f.mul(rk.outputs['Bedrock'], f.sub(1., rg.outputs['Sediment']))),
                        ('sediment_plain', rg.outputs['Sediment']), ('canyon', vl.outputs['Valley']),
                        ('trench', tr.outputs['Trench']), ('depth_m', f.mul(bound.outputs['Z'], -1.))]:
        store = f.node('GeometryNodeStoreNamedAttribute', name)
        store.data_type = 'FLOAT'; store.domain = 'POINT'
        store.inputs['Name'].default_value = name
        f.wire(geometry, store.inputs['Geometry']); f.wire(value, store.inputs['Value'])
        geometry = store.outputs['Geometry']
    shade = f.node('GeometryNodeSetShadeSmooth'); shade.domain = 'FACE'
    f.wire(geometry, shade.inputs['Geometry'])
    material = f.node('GeometryNodeSetMaterial'); material.inputs['Material'].default_value = mat
    f.wire(shade.outputs['Geometry'], material.inputs['Geometry'])
    return f.finish(Geometry=material.outputs['Geometry']).g


def camera(collection, name, location, target, ortho=None):
    data = bpy.data.cameras.new(name)
    data.clip_start = 1.; data.clip_end = 60000.
    data.lens = 43.
    obj = bpy.data.objects.new(name, data); collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        data.type = 'ORTHO'; data.ortho_scale = ortho
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=849231)
    ap.add_argument('--render', action='store_true')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if bpy.data.filepath:
        raise RuntimeError('Run in a separate --background --factory-startup process.')
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    scene = bpy.context.scene
    scene.name = '01 / MACRO SEAFLOOR / 10km x 10km'
    scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.
    scene.unit_settings.length_unit = 'METERS'
    terrain = bpy.data.collections.new('01 / TERRAIN / only world geometry')
    review = bpy.data.collections.new('90 / REVIEW / cameras and light only')
    scene.collection.children.link(terrain); scene.collection.children.link(review)
    mesh = bpy.data.meshes.new('Procedural host - geometry is generated live')
    obj = bpy.data.objects.new('MACRO_SEAFLOOR', mesh); terrain.objects.link(obj)
    gn = master(geology_material())
    mod = obj.modifiers.new('WORLD_GENERATOR', 'NODES'); mod.node_group = gn
    for s in gn.interface.items_tree:
        if s.item_type == 'SOCKET' and s.in_out == 'INPUT':
            getattr(mod.properties.inputs, s.identifier).value = args.seed if s.name == 'WORLD_SEED' else s.default_value
    obj['Stage'] = '01 - macro geology only'
    obj['WORLD_SIZE_M'] = '10000 x 10000'
    obj['SEA_LEVEL_Z_M'] = 0.
    obj['SHIPPING_CLEARANCE_M'] = 50.
    obj['DEPTH_RULE'] = 'All terrain below -50m and above -350m; negative Z is depth'
    obj['SEED_CONTROL'] = 'Modifier > WORLD_GENERATOR > WORLD_SEED (live, no scripts required)'
    obj['Surface_contract'] = 'Continuous open heightfield. Vertical caves and lower layers belong to later stages.'
    scene['generator_root'] = str(ROOT)
    scene['reference_scope'] = 'Only upper 0-350m layer. No ecology, crystals, scatter, water mesh or deeper layers.'
    scene['horizontal_extent_m'] = [-5000., 5000., -5000., 5000.]
    overview = camera(review, 'REVIEW_01 / true-scale overview', (11200., -14700., 12600.), (0., 0., -190.), 15100.)
    camera(review, 'REVIEW_02 / bathymetry plan', (0., 0., 15000.), (0., 0., -200.), 10900.)
    camera(review, 'REVIEW_03 / canyon approach', (-1700., -2600., 360.), (50., 1550., -170.))
    sun_data = bpy.data.lights.new('Survey raking light', 'SUN'); sun_data.energy = 3.
    sun_data.angle = math.radians(9.)
    sun = bpy.data.objects.new('Survey raking light', sun_data); review.objects.link(sun)
    sun.rotation_euler = (math.radians(67), math.radians(-15), math.radians(-30))
    world = bpy.data.worlds.new('Cold neutral review background'); world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .14, .19, 1.)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .45
    scene.world = world; scene.camera = overview
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 24; scene.cycles.use_denoising = True
    scene.render.resolution_x = 1700; scene.render.resolution_y = 1400; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active; sp.clip_start = .5; sp.clip_end = 100000.
            sp.region_3d.view_distance = 15000.
            sp.region_3d.view_location = (0., 0., -200.)
            sp.region_3d.view_rotation = overview.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective = 'CAMERA'
            sp.region_3d.view_camera_zoom = 0.
            sp.region_3d.view_camera_offset = (0., 0.)
            sp.shading.type = 'SOLID'; sp.shading.light = 'STUDIO'
            sp.shading.color_type = 'MATERIAL'; sp.shading.show_cavity = True
            sp.shading.cavity_type = 'BOTH'; sp.overlay.show_floor = False
            sp.overlay.show_axis_x = False; sp.overlay.show_axis_y = False
            sp.overlay.show_extras = False
        elif area.type == 'PROPERTIES':
            area.spaces.active.context = 'MODIFIER'
    for name in ('build_macro.py', 'reference_analysis_tr.md', 'README.md'):
        path = ROOT/name
        if path.exists():
            bpy.data.texts.load(str(path))
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v01.blend'))
    print('MACRO_SAVED', bpy.data.filepath, flush=True)
    if args.render:
        scene.render.filepath = str(ROOT/'Macro_Overview.png')
        bpy.ops.render.render(write_still=True)
        print('MACRO_RENDERED', flush=True)


if __name__ == '__main__':
    main()
