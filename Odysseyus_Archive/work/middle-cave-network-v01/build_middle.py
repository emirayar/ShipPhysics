"""Middle caves: seeded graph -> curves/chamber instances -> local volumes -> solid rock.

Run in Blender. The Upper generator and all original vertex positions are retained.
Only a separate, removable boolean modifier cuts the six qualified entry mouths.
"""
import bpy, math, json, sys, time, hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import plan_network as planner
PREFIX='MIDDLE / '

def log(*args):print('[MIDDLE]',*args,flush=True)
def collection(name,parent=None):
    c=bpy.data.collections.new(PREFIX+name);(parent or bpy.context.scene.collection).children.link(c);return c
def mesh_obj(name,verts,faces,coll,edges=None):
    m=bpy.data.meshes.new(PREFIX+name);m.from_pydata(verts,edges or [],faces);m.update()
    o=bpy.data.objects.new(PREFIX+name,m);coll.objects.link(o);return o
def attr(mesh,name,kind,values):
    a=mesh.attributes.new(name,kind,'POINT');a.data.foreach_set('vector' if kind=='FLOAT_VECTOR' else 'value',np.array(values).ravel())
def group(name):
    g=bpy.data.node_groups.new(PREFIX+name,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    i=g.nodes.new('NodeGroupInput');o=g.nodes.new('NodeGroupOutput');return g,i,o
def node(g,kind,name=None):
    n=g.nodes.new(kind)
    if name:n.label=name;n.name=name
    return n
def link(g,a,output,b,input):g.links.new(a.outputs[output],b.inputs[input])
def object_info(g,obj):
    n=node(g,'GeometryNodeObjectInfo');n.inputs['Object'].default_value=obj;n.transform_space='ORIGINAL';return n
def named(g,name,kind='FLOAT'):
    n=node(g,'GeometryNodeInputNamedAttribute');n.data_type=kind;n.inputs['Name'].default_value=name;return n
def material():
    m=bpy.data.materials.new(PREFIX+'deformed sedimentary rock');m.diffuse_color=(.12,.16,.17,1);m.use_nodes=True
    g=m.node_tree;n=g.nodes;bs=n.get('Principled BSDF');bs.inputs['Roughness'].default_value=.88
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=.022;tex.inputs['Detail'].default_value=2
    geom=n.new('ShaderNodeNewGeometry');g.links.new(geom.outputs['Position'],tex.inputs['Vector'])
    wave=n.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=.043
    wave.inputs['Distortion'].default_value=5;wave.inputs['Detail Scale'].default_value=.05
    g.links.new(geom.outputs['Position'],wave.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(.075,.095,.10,1)
    ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(.14,.16,.155,1)
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=.12
    g.links.new(tex.outputs['Fac'],mix.inputs[1]);g.links.new(wave.outputs['Fac'],mix.inputs[2])
    g.links.new(mix.outputs[0],ramp.inputs[0]);g.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    return m

def layout(g):
    # Readable stages, without depending on optional UI operators.
    for i,n in enumerate(g.nodes):n.location=((i%6)*235,-(i//6)*300);n.width=200

def resurvey_upper():
    """Refresh the geological input when regenerating against an edited Upper."""
    upper=bpy.data.objects['MACRO_SEAFLOOR'];switches=[]
    for mod in upper.modifiers:
        if mod.name.startswith('MIDDLE_ENTRY'):
            switches.append((mod,mod.show_viewport));mod.show_viewport=False
    try:
        ev=upper.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
        n=int(round(len(v)**.5))
        if n*n!=len(v):raise ValueError('Upper must have its regular grid, with Transition Strength zero, before cave planning.')
        if not np.allclose(v[:,:2].max(0)-v[:,:2].min(0),(10000,10000),atol=.01):raise ValueError('This Middle generator expects the existing 10 km Upper.')
        payload={'vertices':v}
        for key in ('geological_activity','fault_density','canyon_depth','rock_exposure'):
            a=me.attributes.get(key)
            if not a or a.domain!='POINT':raise ValueError('Missing Upper geological field: '+key)
            data=np.empty(len(v),np.float32);a.data.foreach_get('value',data);payload[key]=data
        ev.to_mesh_clear()
        # Keep the original survey immutable; regenerated cave graphs use this refresh.
        np.savez_compressed(ROOT/'inputs/upper_current_survey.npz',**payload)
        return planner.Survey(ROOT/'inputs/upper_current_survey.npz')
    finally:
        for mod,state in switches:mod.show_viewport=state

def chamber_group(mat):
    g,gi,go=group('GN / chamber instances')
    ico=node(g,'GeometryNodeMeshIcoSphere','Coarse macro chamber');ico.inputs['Radius'].default_value=1;ico.inputs['Subdivisions'].default_value=3
    pos=node(g,'GeometryNodeInputPosition');noise=node(g,'ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.3;noise.inputs['Detail'].default_value=1.2
    link(g,pos,0,noise,'Vector');sub=node(g,'ShaderNodeMath');sub.operation='MULTIPLY_ADD';sub.inputs[1].default_value=.55;sub.inputs[2].default_value=.73;link(g,noise,'Fac',sub,0)
    scale=node(g,'ShaderNodeVectorMath');scale.operation='SCALE';link(g,pos,0,scale,0);link(g,sub,0,scale,'Scale')
    setp=node(g,'GeometryNodeSetPosition');link(g,ico,'Mesh',setp,'Geometry');link(g,scale,'Vector',setp,'Position')
    inst=node(g,'GeometryNodeInstanceOnPoints');link(g,gi,'Geometry',inst,'Points');link(g,setp,'Geometry',inst,'Instance')
    axes=named(g,'chamber_axes','FLOAT_VECTOR');rot=named(g,'chamber_rotation','FLOAT_VECTOR')
    link(g,axes,'Attribute',inst,'Scale');link(g,rot,'Attribute',inst,'Rotation')
    realize=node(g,'GeometryNodeRealizeInstances');link(g,inst,'Instances',realize,'Geometry');link(g,realize,'Geometry',go,'Geometry');layout(g)
    return g

def cavity_group(curves,chambers,voxel,rough,mat):
    g,gi,go=group('GN / local cavity union / '+curves.name.split('/')[-1])
    cu=object_info(g,curves);ch=object_info(g,chambers)
    profile=node(g,'GeometryNodeCurvePrimitiveCircle','Asymmetric passage profile');profile.inputs['Resolution'].default_value=12;profile.inputs['Radius'].default_value=1
    stretch=node(g,'GeometryNodeTransform');stretch.inputs['Scale'].default_value=(1,.77,1);link(g,profile,'Curve',stretch,'Geometry')
    tube=node(g,'GeometryNodeCurveToMesh','Variable radius paths');tube.inputs['Fill Caps'].default_value=True
    link(g,cu,'Geometry',tube,'Curve');link(g,stretch,'Geometry',tube,'Profile Curve')
    radius=node(g,'GeometryNodeInputRadius','Authored passage radius');link(g,radius,'Radius',tube,'Scale')
    join=node(g,'GeometryNodeJoinGeometry','Chambers + tunnels + shafts');link(g,tube,'Mesh',join,'Geometry');link(g,ch,'Geometry',join,'Geometry')
    pos=node(g,'GeometryNodeInputPosition');noise=node(g,'ShaderNodeTexNoise','Macro fractured walls');noise.inputs['Scale'].default_value=.043;noise.inputs['Detail'].default_value=1.3
    link(g,pos,'Position',noise,'Vector')
    sub=node(g,'ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=(.5,.5,.5);link(g,noise,'Color',sub,0)
    sc=node(g,'ShaderNodeVectorMath');sc.operation='SCALE';sc.inputs['Scale'].default_value=5*rough;link(g,sub,'Vector',sc,0)
    deform=node(g,'GeometryNodeSetPosition','Meso deformation only');link(g,join,'Geometry',deform,'Geometry');link(g,sc,'Vector',deform,'Offset')
    volume=node(g,'GeometryNodeMeshToSDFGrid','Sparse volume per network');volume.inputs['Voxel Size'].default_value=voxel;volume.inputs['Band Width'].default_value=3
    link(g,deform,'Geometry',volume,'Mesh')
    surface=node(g,'GeometryNodeGridToMesh','Connected traversable cavity');surface.inputs['Threshold'].default_value=0;surface.inputs['Adaptivity'].default_value=.05
    link(g,volume,'SDF Grid',surface,'Grid')
    smooth=node(g,'GeometryNodeSetShadeSmooth');link(g,surface,'Mesh',smooth,'Geometry')
    sm=node(g,'GeometryNodeSetMaterial');sm.inputs['Material'].default_value=mat;link(g,smooth,'Geometry',sm,'Geometry');link(g,sm,'Geometry',go,'Geometry');layout(g)
    return g

def curves_obj(net,coll):
    cu=bpy.data.curves.new(PREFIX+f'Paths {net["id"]:02}','CURVE');cu.dimensions='3D';cu.resolution_u=1
    for e in net['edges']:
        sp=cu.splines.new('POLY');sp.points.add(len(e['points'])-1)
        for pt,xyz,r in zip(sp.points,e['points'],e['radii']):pt.co=(*xyz,1);pt.radius=r;pt.tilt=.25*math.sin(xyz[2]*.02)
    o=bpy.data.objects.new(cu.name,cu);coll.objects.link(o);return o

def boolean_group(cavities,name,flip=False):
    g,gi,go=group(name);last=gi;out='Geometry'
    if cavities:
        join=node(g,'GeometryNodeJoinGeometry','Only cavities intersecting this module')
        for cav in cavities:info=object_info(g,cav);link(g,info,'Geometry',join,'Geometry')
        boolean=node(g,'GeometryNodeMeshBoolean','Actual rock minus void');boolean.operation='DIFFERENCE';boolean.solver='MANIFOLD'
        link(g,gi,'Geometry',boolean,'Mesh 1');link(g,join,'Geometry',boolean,'Mesh 2');last=boolean;out='Mesh'
    finish_rock_contact(g,last,out,go);layout(g);return g

def finish_rock_contact(g,last,out,go):
    # Upper already supplies this boundary. Avoid overlapping contact faces at mouths.
    # The watertight Boolean result remains available upstream and as an export option.
    keep=g.interface.new_socket(name='Include Upper Contact Surface',in_out='INPUT',socket_type='NodeSocketBool');keep.default_value=False
    gi=next(n for n in g.nodes if n.type=='GROUP_INPUT')
    contact=named(g,'upper_contact_surface','BOOLEAN');delete=node(g,'GeometryNodeDeleteGeometry','Omit duplicate Upper contact faces');delete.domain='FACE';delete.mode='ALL'
    link(g,last,out,delete,'Geometry');link(g,contact,'Attribute',delete,'Selection')
    switch=node(g,'GeometryNodeSwitch','Optional closed rock export');switch.input_type='GEOMETRY'
    link(g,gi,'Include Upper Contact Surface',switch,'Switch');link(g,delete,'Geometry',switch,'False');link(g,last,out,switch,'True');link(g,switch,'Output',go,'Geometry')

def entrance_cutter(cavity,entry,coll,nid):
    o=mesh_obj(f'ENTRY CUTTER {nid:02}',[],[],coll)
    g,gi,go=group(f'GN / local entry {nid:02}')
    info=object_info(g,cavity);cube=node(g,'GeometryNodeMeshCube');cube.inputs['Size'].default_value=(600,600,450)
    tr=node(g,'GeometryNodeTransform');tr.inputs['Translation'].default_value=(*entry['position'][:2],-225)
    link(g,cube,'Mesh',tr,'Geometry')
    boolean=node(g,'GeometryNodeMeshBoolean','Restrict cut to the surveyed entry');boolean.operation='INTERSECT';boolean.solver='MANIFOLD'
    link(g,info,'Geometry',boolean,'Mesh');link(g,tr,'Geometry',boolean,'Mesh');link(g,boolean,'Mesh',go,'Geometry')
    o.modifiers.new('LOCAL_ENTRY_VOLUME','NODES').node_group=g;o.hide_render=True;o.hide_set(True);layout(g);return o

def module_top(s,ix,iy,coll,mat,bottom=-1800):
    # Exact Upper samples, no resampling or approximate top: 2 km modular solid blocks.
    span=(s.n-1)//5;i0=ix*span;j0=iy*span
    grid=s.v.reshape(s.n,s.n,3)[i0:i0+span+1,j0:j0+span+1,:].copy();grid[:,:,2]-=.04
    n=span+1;verts=grid.reshape(-1,3).tolist();faces=[]
    for i in range(span):
        for j in range(span):a=i*n+j;faces.append((a,a+n,a+n+1,a+1))
    boundary=list(range(0,n))+[i*n+n-1 for i in range(1,n)]+[span*n+j for j in range(span-1,-1,-1)]+[i*n for i in range(span-1,0,-1)]
    # boundary above runs counter-clockwise in XY? top loops use +X then +Y.
    bot=[]
    for a in boundary:bot.append(len(verts));verts.append([verts[a][0],verts[a][1],bottom])
    for k,a in enumerate(boundary):q=(k+1)%len(boundary);faces.append((a,boundary[q],bot[q],bot[k]))
    faces.append(tuple(reversed(bot)))
    o=mesh_obj(f'ROCK {ix}{iy}',verts,faces,coll);o.data.materials.append(mat)
    # Recalculate solid shell normals, robust to border winding.
    import bmesh
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    contact=o.data.attributes.new('upper_contact_surface','BOOLEAN','FACE')
    contact.data.foreach_set('value',[all(v<n*n for v in poly.vertices) for poly in o.data.polygons])
    return o

def camera(name,loc,target,coll,ortho=None):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);coll.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    d.clip_end=40000;d.clip_start=.1
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    else:d.lens=22
    return o

def inspection_scene(graph,world):
    old=bpy.data.scenes.get('REVIEW / cavity network inspection')
    if old:bpy.data.scenes.remove(old)
    for o in list(bpy.data.objects):
        if o.name.startswith('CAVE REVIEW /'):bpy.data.objects.remove(o,do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name.startswith('CAVE REVIEW /'):bpy.data.collections.remove(c)
    review=bpy.data.scenes.new('REVIEW / cavity network inspection');review.world=world
    col=bpy.data.collections.new('CAVE REVIEW / positive empty-space volumes');review.collection.children.link(col)
    colors=[(.26,.52,.57,1),(.45,.57,.34,1),(.55,.42,.28,1),(.35,.47,.62,1),(.54,.35,.45,1),(.43,.55,.55,1),(.47,.42,.60,1),(.57,.55,.40,1)]
    for net in graph['networks']:
        src=bpy.data.objects[f'MIDDLE / VOID {net["id"]:02}'];o=src.copy();o.name=f'CAVE REVIEW / network {net["id"]:02}';col.objects.link(o)
        o.hide_render=False;o.hide_viewport=False;o.color=colors[net['id']%len(colors)]
    cam=camera('CAVE REVIEW / camera',(11000,-14500,7800),(0,0,-550),col,15000);review.camera=cam
    review.render.engine='BLENDER_WORKBENCH';review.display.shading.light='STUDIO';review.display.shading.color_type='OBJECT'
    review.display.shading.show_shadows=True;review.display.shading.show_cavity=True;review.display.shading.cavity_type='BOTH';review.display.shading.background_type='WORLD'
    review.render.resolution_x=1700;review.render.resolution_y=1150;review.render.resolution_percentage=100
    return review

def build(params=None):
    start=time.time();scene=bpy.context.scene
    if scene.name.startswith('REVIEW /'):
        scene=bpy.data.scenes.get('MIDDLE / Upper preserved + natural cave networks') or scene
        if bpy.context.window:bpy.context.window.scene=scene
    p=dict(planner.DEFAULTS);p.update(params or {})
    s=resurvey_upper();g=planner.generate(p,s);g['survey']='inputs/upper_current_survey.npz'
    old=bpy.data.scenes.get('REVIEW / cavity network inspection')
    if old:bpy.data.scenes.remove(old)
    for o in list(bpy.data.objects):
        if o.name.startswith('CAVE REVIEW /'):bpy.data.objects.remove(o,do_unlink=True)
    # Only our own generated objects may be replaced on regeneration.
    for o in list(bpy.data.objects):
        if o.name.startswith(PREFIX):bpy.data.objects.remove(o,do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name.startswith(PREFIX):bpy.data.collections.remove(c)
    upper=bpy.data.objects['MACRO_SEAFLOOR']
    for m in list(upper.modifiers):
        if m.name.startswith('MIDDLE_ENTRY'):upper.modifiers.remove(m)
    (ROOT/'network_graph.json').write_text(json.dumps(g,indent=2))
    log('Graph',planner.stats(g))
    master=collection('01 / solid geology');sources=collection('02 / editable graph sources');voids=collection('03 / cavity volumes');review=collection('90 / review cameras')
    mat=material();cg=chamber_group(mat);cavities=[];bounds=[];source_objs=[]
    for net in g['networks']:
        nid=net['id'];sub=collection(f'Network {nid:02} / paths chambers mouths',sources)
        curves=curves_obj(net,sub);points=mesh_obj(f'Chambers {nid:02}',[n['position'] for n in net['nodes']],[],sub)
        attr(points.data,'chamber_axes','FLOAT_VECTOR',[n['axes'] for n in net['nodes']])
        attr(points.data,'chamber_rotation','FLOAT_VECTOR',[(.10*math.sin(n['shape_seed']),.13*math.cos(n['shape_seed']),n['rotation']) for n in net['nodes']])
        mod=points.modifiers.new('CHAMBER_INSTANCES','NODES');mod.node_group=cg
        empty=mesh_obj(f'VOID {nid:02}',[],[],voids)
        voxel=2.5 if net['entrance'] and net['entrance']['width']<20 else 3.8
        mod=empty.modifiers.new('CAVITY_UNION','NODES');mod.node_group=cavity_group(curves,points,voxel,p['CAVE ROUGHNESS'],mat)
        empty['network_id']=nid;empty['voxel_size_m']=voxel;empty['graph_cycles']=net['cycle_rank'];empty['closed_network']=net['closed']
        empty['role']='Hidden cutter. Positive void volume; playable rock is in solid geology.'
        cavities.append(empty);source_objs.extend([curves,points])
        # Conservative bounds from paths + node extents.
        coords=np.array([pt for e in net['edges'] for pt in e['points']]);maxr=max(max(n['axes']) for n in net['nodes'])+40
        bounds.append((coords.min(axis=0)-maxr,coords.max(axis=0)+maxr))
        curves.hide_render=True;curves.hide_set(True);points.hide_render=True;points.hide_set(True)
        empty.hide_render=True;empty.hide_set(True)
        log('Built procedural network',nid)
    for ix in range(5):
        for iy in range(5):
            rock=module_top(s,ix,iy,master,mat,bottom=-1800*p['CAVE DEPTH'])
            lo=np.array([-5000+ix*2000,-5000+iy*2000]);hi=lo+2000
            relevant=[o for o,(b0,b1) in zip(cavities,bounds) if np.all(b1[:2]>lo) and np.all(b0[:2]<hi)]
            mod=rock.modifiers.new('ROCK_MINUS_CAVE_NETWORK','NODES');mod.node_group=boolean_group(relevant,f'GN / rock cell {ix}{iy}')
            rock['cavity_networks']=[int(o['network_id']) for o in relevant];rock['module_size_m']=2000
    # Open surface difference preserves every unaffected coordinate and the original generator.
    # An open surface needs exact rather than manifold solid boolean.
    eg,gi,go=group('GN / reversible Upper entry openings')
    join=node(eg,'GeometryNodeJoinGeometry')
    for c,net in zip(cavities,g['networks']):
        if net['entrance']:
            cutter=entrance_cutter(c,net['entrance'],sources,net['id'])
            info=object_info(eg,cutter);link(eg,info,'Geometry',join,'Geometry')
    boolean=node(eg,'GeometryNodeMeshBoolean');boolean.operation='DIFFERENCE';boolean.solver='EXACT';boolean.inputs['Hole Tolerant'].default_value=True
    link(eg,gi,'Geometry',boolean,'Mesh 1');link(eg,join,'Geometry',boolean,'Mesh 2');link(eg,boolean,'Mesh',go,'Geometry');layout(eg)
    mod=upper.modifiers.new('MIDDLE_ENTRY / disable to restore untouched Upper','NODES');mod.node_group=eg
    mod.show_viewport=True;mod.show_render=True
    ctrl=bpy.data.objects.new(PREFIX+'GENERATOR CONTROLS',None);sources.objects.link(ctrl);ctrl.empty_display_type='PLAIN_AXES';ctrl.empty_display_size=50
    for key,value in p.items():
        ctrl[key]=value
        ctrl.id_properties_ui(key).update(description='Change value and press Regenerate Middle in the Middle Caves sidebar. Upper terrain is sampled, never regenerated.')
    ctrl['GENERATOR_SCRIPT']=str(ROOT/'build_middle.py');ctrl['UPPER_SURVEY']=str(ROOT/'inputs/upper_survey.npz')
    overview=camera(PREFIX+'REVIEW / network section', (11000,-14500,7800),(0,0,-550),review,13000)
    for net in g['networks']:
        if net['entrance']:
            q=np.array(net['entrance']['position']);loc=q+[110,-150,160];loc[2]=max(loc[2],float(s.sample(loc[:2]))+80)
            camera(PREFIX+f'REVIEW / entrance {net["id"]:02}',loc,q+[0,0,-20],review)
    deepnet=max(g['networks'],key=lambda net:max(n['diameter'] for n in net['nodes']))
    cavern=max(deepnet['nodes'],key=lambda n:n['diameter']);q=np.array(cavern['position'])
    size=cavern['diameter'];theta=cavern['rotation'];rot=np.array([[math.cos(theta),-math.sin(theta),0],[math.sin(theta),math.cos(theta),0],[0,0,1]])
    axes=np.array(cavern['axes']);loc=q+rot@(axes*np.array([-.48,-.12,-.10]));target=q+rot@(axes*np.array([.5,.2,-.4]))
    cam=camera(PREFIX+'REVIEW / cavern interior',loc,target,review)
    for i,(offset,power) in enumerate([((0,0,20),300000),((85,45,8),250000),((-75,-40,0),110000)]):
        d=bpy.data.lights.new(PREFIX+f'Inspection light {i}','POINT');d.energy=power;d.shadow_soft_size=18
        o=bpy.data.objects.new(d.name,d);review.objects.link(o);o.location=q+offset
    scene['Middle cave generator']=str(ROOT/'build_middle.py');scene['Middle network statistics']=json.dumps(planner.stats(g))
    scene['Middle Upper rule']='Original generator preserved. Removable MIDDLE_ENTRY modifier only opens surveyed low points.'
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    for fn in ('plan_network.py','build_middle.py','middle_controls.py'):
        if (ROOT/fn).exists():
            old=bpy.data.texts.get(fn)
            if old:bpy.data.texts.remove(old)
            t=bpy.data.texts.load(str(ROOT/fn));t.use_module=False
    scene.name='MIDDLE / Upper preserved + natural cave networks'
    inspection_scene(g,scene.world)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Caves_v01.blend'))
    log('Saved procedural build',round(time.time()-start,1),'s')
    return g

if __name__=='__main__':build()
