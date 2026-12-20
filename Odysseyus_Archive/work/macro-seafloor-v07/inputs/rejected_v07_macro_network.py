"""Seeded kilometre-scale geological fields with no geographic exclusion zones.

Shared by the base and structural generators. There are no region centers,
southwest exceptions, reserved plains, or finite canyon-length gates here.
"""


def geology_network(f, u, v, seed):
    vec=f.vec(u,v)
    # Continuous deformation of the whole coordinate domain; no tile seams.
    a=f.add(f.mul(u,.83),f.mul(v,.19),
            f.mul(f.noise(vec,.00062,f.add(seed,101.),1.5),430.))
    b=f.add(f.mul(v,1.08),
            f.mul(f.noise(vec,.00049,f.add(seed,173.),1.5),410.))
    # Seed offsets change the cells themselves, not just the camera/world pose.
    seeded=f.vec(f.add(a,f.mul(seed,137.)),f.add(b,f.mul(seed,-91.)))
    edge=f.node('ShaderNodeTexVoronoi','World-wide connected tectonic boundaries, 1-3 km')
    edge.voronoi_dimensions='2D';edge.feature='DISTANCE_TO_EDGE'
    f.wire(seeded,edge.inputs['Vector']);edge.inputs['Scale'].default_value=.00048
    edge.inputs['Randomness'].default_value=.82
    distance=f.mul(edge.outputs['Distance'],1/.00048)
    cell=f.node('ShaderNodeTexVoronoi','Shared seeded block elevations')
    cell.voronoi_dimensions='2D';cell.feature='F1';cell.distance='EUCLIDEAN'
    f.wire(seeded,cell.inputs['Vector']);cell.inputs['Scale'].default_value=.00048
    cell.inputs['Randomness'].default_value=.82
    split=f.node('ShaderNodeSeparateXYZ');f.wire(cell.outputs['Color'],split.inputs[0])
    identity=split.outputs['X']
    broad=f.noise(vec,.00038,f.add(seed,47.),1.)
    # High interiors and connected low boundaries describe one macro surface.
    plateau=f.smooth(distance,215.,295.)
    valley=f.sub(1.,f.smooth(distance,125.,220.))
    canyon=f.sub(1.,f.smooth(distance,42.,88.))
    trench_region=f.smooth(f.noise(vec,.00031,f.add(seed,227.),1.),.09,.27)
    trench=f.mul(canyon,trench_region)
    cap=f.add(-88.,f.mul(identity,-53.),f.mul(broad,13.))
    rock=f.add(f.mul(plateau,.85),f.mul(canyon,.7))
    # Rare potential connections follow the new canyon network for every seed.
    portal_field=f.noise(vec,.0009,f.add(seed,379.),1.)
    province=f.mul(f.sub(1.,f.smooth(distance,100.,220.)),f.smooth(portal_field,.10,.25))
    mouth=f.mul(f.sub(1.,f.smooth(distance,60.,115.)),f.smooth(portal_field,.18,.29))
    return dict(distance=distance,plateau=plateau,valley=valley,canyon=canyon,
                trench=trench,cap=cap,broad=broad,rock=rock,
                province=province,mouth=mouth,identity=identity)
