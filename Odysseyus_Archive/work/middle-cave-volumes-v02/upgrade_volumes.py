"""Add adjustable macro volumes around the existing, immutable Middle graph."""
import bpy, bmesh, sys, json, math, hashlib, time
import numpy as np
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT.parent/'middle-cave-network-v01'))
import volume_fields as fields
import build_middle as base
from build_middle import node,link,object_info,group
MAIN='MIDDLE / Upper preserved + natural cave networks'
REVIEW='REVIEW / cavity network inspection'
PREFIX='VOLUME V02 / '

def log(*x):print('[VOLUME V02]',*x,flush=True)
def state():return json.loads((ROOT/'inputs/frozen_state.json').read_text())
def verify_graph():
    st=state();g=fields.load_graph()
    for n in g['networks']:
        src=bpy.data.objects[st['objects'][str(n['id'])]['paths']]
        coords=np.array([p.co[:3] for s in src.data.splines for p in s.points],np.float32)
        assert hashlib.sha256(coords.tobytes()).hexdigest()==st['path_hashes'][str(n['id'])], 'Original centerlines changed'
        centres=bpy.data.objects[st['objects'][str(n['id'])]['chambers']]
        actual=np.array([v.co[:] for v in centres.data.vertices])
        assert np.allclose(actual,[v['position'] for v in n['nodes']],atol=.001),'Original node centres changed'
    return fields.hash_graph(g)

def hidden(o):
    o.hide_render=True
    try:o.hide_set(True)
    except RuntimeError:pass
    return o

def surface_extension(path):
    """Carry the mouth cutter above the entire local relief, not just its deepest point."""
    points=list(path['points']);radii=list(path['radii'])
    if path['role']!='ENTRANCE':return points,radii,0,None
    x,y,z=points[0];radius=radii[0]
    survey=np.load(ROOT/'inputs/upper_survey.npz')['vertices']
    footprint=radius*1.35+25
    local=survey[(np.abs(survey[:,0]-x)<=footprint)&(np.abs(survey[:,1]-y)<=footprint)]
    top=max(z+35,float(local[:,2].max())+35)
    prefix=[[x,y,top],[x,y,z+(top-z)*.67],[x,y,z+(top-z)*.33]]
    info={'original_cap_z':z,'new_cap_z':top,'local_highest_terrain_z':float(local[:,2].max()),'nominal_mouth_width_m':radius*2}
    return prefix+points,[radius*1.08,radius*1.04,radius*1.015]+radii,3,info

def curve(name,paths,coll,source,edge_filter):
    o=bpy.data.objects.get(PREFIX+name)
    data=bpy.data.curves.new(PREFIX+name,'CURVE');data.dimensions='3D';data.resolution_u=1
    for path in paths:
        if not edge_filter(path):continue
        old=source.data.splines[path['edge']]
        points,radii,offset,extension=surface_extension(path)
        sp=data.splines.new('POLY');sp.points.add(len(points)-1)
        for i,(pt,xyz,r) in enumerate(zip(sp.points,points,radii)):
            pt.co=(*xyz,1);pt.radius=r;pt.tilt=old.points[max(0,i-offset)].tilt
    if o:
        old=o.data;o.data=data
        if not old.users:bpy.data.curves.remove(old)
    else:o=bpy.data.objects.new(PREFIX+name,data);coll.objects.link(o)
    o['role']='Volume helper: exact original centreline, independent radius field'
    if any(p['role']=='ENTRANCE' and edge_filter(p) for p in paths):
        o['role']='Original entrance path plus an above-surface cutting extension; original graph unchanged'
    return hidden(o)

def roof_envelope(nid,net,coll,thickness):
    name=PREFIX+f'Protected rock envelope {nid:02}'
    old=bpy.data.objects.get(name)
    xyz=np.array([p for e in net['paths'] for p in e['points']]);lo=np.maximum(xyz.min(0)[:2]-1100,-4990);hi=np.minimum(xyz.max(0)[:2]+1100,4990)
    survey=np.load(ROOT/'inputs/upper_survey.npz')['vertices'].reshape(801,801,3)
    xs=np.linspace(lo[0],hi[0],int(np.ceil((hi[0]-lo[0])/40))+1);ys=np.linspace(lo[1],hi[1],int(np.ceil((hi[1]-lo[1])/40))+1)
    verts=[];faces=[];ny=len(ys)
    # Conservative minimum over a 100m neighbourhood keeps the envelope below the exact Upper surface.
    for x in xs:
        for y in ys:
            i=int(round((x+5000)/12.5));j=int(round((y+5000)/12.5))
            z=float(survey[max(0,i-4):min(801,i+5),max(0,j-4):min(801,j+5),2].min())-thickness
            verts.append((float(x),float(y),z))
    for i in range(len(xs)-1):
        for j in range(ny-1):a=i*ny+j;faces.append((a,a+ny,a+ny+1,a+1))
    border=list(range(ny))+[i*ny+ny-1 for i in range(1,len(xs))]+[(len(xs)-1)*ny+j for j in range(ny-2,-1,-1)]+[i*ny for i in range(len(xs)-2,0,-1)]
    bot=[]
    for a in border:bot.append(len(verts));verts.append((*verts[a][:2],-1770))
    for k,a in enumerate(border):q=(k+1)%len(border);faces.append((a,border[q],bot[q],bot[k]))
    faces.append(tuple(reversed(bot)))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    if old:
        previous=old.data;old.data=me
        if not previous.users:bpy.data.meshes.remove(previous)
        o=old
    else:o=bpy.data.objects.new(name,me);coll.objects.link(o)
    return hidden(o)

def chamber_helpers(nid,specs,coll,cg):
    name=PREFIX+f'Chamber lobes {nid:02}';o=bpy.data.objects.get(name)
    me=bpy.data.meshes.new(name);me.from_pydata([s['position'] for s in specs],[],[]);me.update()
    base.attr(me,'chamber_axes','FLOAT_VECTOR',[s['axes'] for s in specs])
    rotations=[Vector(s['direction']).to_track_quat('X','Z').to_euler()[:] if 'direction' in s else s['rotation'] for s in specs]
    base.attr(me,'chamber_rotation','FLOAT_VECTOR',rotations)
    if o:
        old=o.data;o.data=me
        if not old.users:bpy.data.meshes.remove(old)
    else:o=bpy.data.objects.new(name,me);coll.objects.link(o);o.modifiers.new('ORGANIC_CHAMBERS','NODES').node_group=cg
    o['role']='Asymmetric volume lobes; these are not new graph nodes'
    return hidden(o)

def tube_nodes(g,curves):
    info=object_info(g,curves)
    profile=node(g,'GeometryNodeCurvePrimitiveCircle','Elliptical macro passage');profile.inputs['Resolution'].default_value=20
    profile.inputs['Radius'].default_value=1
    stretch=node(g,'GeometryNodeTransform');stretch.inputs['Scale'].default_value=(1,.79,1);link(g,profile,'Curve',stretch,'Geometry')
    tube=node(g,'GeometryNodeCurveToMesh','Centreline + radius field');tube.inputs['Fill Caps'].default_value=True
    link(g,info,'Geometry',tube,'Curve');link(g,stretch,'Geometry',tube,'Profile Curve')
    radius=node(g,'GeometryNodeInputRadius');link(g,radius,'Radius',tube,'Scale')
    return tube

def sdf_surface(g,source,out,voxel,iterations=2):
    sdf=node(g,'GeometryNodeMeshToSDFGrid','Sparse signed distance union');sdf.inputs['Voxel Size'].default_value=voxel;sdf.inputs['Band Width'].default_value=3
    link(g,source,out,sdf,'Mesh')
    fillet=node(g,'GeometryNodeSDFGridFillet','Blend concave tunnel / chamber junctions');fillet.inputs['Iterations'].default_value=iterations
    link(g,sdf,'SDF Grid',fillet,'Grid')
    surf=node(g,'GeometryNodeGridToMesh','Macro volume boundary');surf.inputs['Threshold'].default_value=0;surf.inputs['Adaptivity'].default_value=.06
    link(g,fillet,'Grid',surf,'Grid');return surf

def cavity_group(nid,body,entry,chambers,envelope,params,mat,has_entry):
    g,gi,go=group(f'GN / V02 immutable graph volume {nid:02}')
    tube=tube_nodes(g,body);ch=object_info(g,chambers);join=node(g,'GeometryNodeJoinGeometry')
    link(g,tube,'Mesh',join,'Geometry');link(g,ch,'Geometry',join,'Geometry')
    pos=node(g,'GeometryNodeInputPosition');noise=node(g,'ShaderNodeTexNoise','Macro wall asymmetry only');noise.inputs['Scale'].default_value=.010;noise.inputs['Detail'].default_value=1.0
    link(g,pos,'Position',noise,'Vector');sub=node(g,'ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=(.5,.5,.5);link(g,noise,'Color',sub,0)
    scale=node(g,'ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=12*params['CAVE ROUGHNESS'];link(g,sub,'Vector',scale,0)
    deform=node(g,'GeometryNodeSetPosition');link(g,join,'Geometry',deform,'Geometry');link(g,scale,'Vector',deform,'Offset')
    surf=sdf_surface(g,deform,'Geometry',params['VOXEL SIZE'],3)
    roof=object_info(g,envelope);clip=node(g,'GeometryNodeMeshBoolean','Keep sealed rock below Upper');clip.operation='INTERSECT';clip.solver='MANIFOLD'
    link(g,surf,'Mesh',clip,'Mesh');link(g,roof,'Geometry',clip,'Mesh');last=clip
    if has_entry:
        et=tube_nodes(g,entry);es=sdf_surface(g,et,'Mesh',1.7,2)
        union=node(g,'GeometryNodeMeshBoolean','Fine entrances join the sealed macro body');union.operation='UNION';union.solver='MANIFOLD'
        link(g,clip,'Mesh',union,'Mesh');link(g,es,'Mesh',union,'Mesh');last=union
    # OpenVDB may produce isolated sub-voxel bubbles at overlapping closed shells.
    # Keep the connected graph-bearing component, rather than those numerical fragments.
    islands=node(g,'GeometryNodeInputMeshIsland','Remove numerical SDF fragments')
    count=node(g,'GeometryNodeAccumulateField');count.data_type='INT';count.domain='POINT';count.inputs['Value'].default_value=1
    link(g,islands,'Island Index',count,'Group ID')
    maximum=node(g,'GeometryNodeAttributeStatistic');maximum.data_type='FLOAT';maximum.domain='POINT'
    link(g,last,'Mesh',maximum,'Geometry');link(g,count,'Total',maximum,'Attribute')
    smaller=node(g,'FunctionNodeCompare');smaller.data_type='FLOAT';smaller.operation='LESS_THAN'
    link(g,count,'Total',smaller,'A');link(g,maximum,'Max',smaller,'B')
    clean=node(g,'GeometryNodeDeleteGeometry','Keep graph-bearing connected volume');clean.domain='POINT'
    link(g,last,'Mesh',clean,'Geometry');link(g,smaller,'Result',clean,'Selection')
    smooth=node(g,'GeometryNodeSetShadeSmooth');link(g,clean,'Geometry',smooth,'Geometry')
    material=node(g,'GeometryNodeSetMaterial');material.inputs['Material'].default_value=mat
    link(g,smooth,'Geometry',material,'Geometry');link(g,material,'Geometry',go,'Geometry');base.layout(g)
    return g

def update(params=None,save=True):
    started=time.time();graph_hash=verify_graph();st=state();graph=fields.load_graph()
    ctrl=bpy.data.objects['MIDDLE / GENERATOR CONTROLS']
    p=dict(fields.DEFAULTS);p.update({k:ctrl[k] for k in p if k in ctrl});p.update(params or {})
    report=fields.make_fields(p);p=report['params']
    main=bpy.data.scenes[MAIN];coll=bpy.data.collections.get(PREFIX+'volume field helpers')
    if not coll:coll=bpy.data.collections.new(PREFIX+'volume field helpers');main.collection.children.link(coll)
    mat=bpy.data.materials.get(PREFIX+'macro rock')
    if not mat:
        mat=bpy.data.materials.new(PREFIX+'macro rock');mat.diffuse_color=(.18,.22,.23,1);mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=mat.diffuse_color;bs.inputs['Roughness'].default_value=.88
    cg=bpy.data.node_groups.get(PREFIX+'chamber shapes')
    if not cg:cg=base.chamber_group(mat);cg.name=PREFIX+'chamber shapes'
    cavities=[];bounds=[]
    for n,net in zip(graph['networks'],report['networks']):
        nid=net['id'];mapping=st['objects'][str(nid)];source=bpy.data.objects[mapping['paths']]
        body=curve(f'Body radii {nid:02}',net['paths'],coll,source,lambda e:e['role']!='ENTRANCE')
        entry=curve(f'Entrance radii {nid:02}',net['paths'],coll,source,lambda e:e['role']=='ENTRANCE')
        ch=chamber_helpers(nid,net['chambers'],coll,cg);roof=roof_envelope(nid,net,coll,p['ROOF THICKNESS'])
        cav=bpy.data.objects[mapping['void']];old=cav.modifiers[0].node_group;old.use_fake_user='V02 immutable graph volume' not in old.name
        ng=cavity_group(nid,body,entry,ch,roof,p,mat,n['entrance'] is not None);cav.modifiers[0].node_group=ng
        cav['voxel_size_m']=p['VOXEL SIZE'];cav['volume_version']=2
        review=bpy.data.objects.get(f'CAVE REVIEW / network {nid:02}')
        if review:review.modifiers[0].node_group=ng
        if not old.users:bpy.data.node_groups.remove(old)
        cavities.append(cav)
        xyz=np.array([q for e in net['paths'] for q in e['points']]);pad=max(max(s['axes'])+s['diameter']*.2 for s in net['chambers'])+p['TUNNEL MAX RADIUS']
        bounds.append((xyz.min(0)-pad,xyz.max(0)+pad))
        log('Volume fields attached; original graph retained',nid)
    # Keep original rock shell meshes; replace only their procedural subtraction groups.
    for rock in [o for o in bpy.data.objects if o.name.startswith('MIDDLE / ROCK ')]:
        ix,iy=map(int,rock.name[-2:]);lo=np.array([-5000+ix*2000,-5000+iy*2000]);hi=lo+2000
        relevant=[o for o,(a,b) in zip(cavities,bounds) if np.all(b[:2]>lo) and np.all(a[:2]<hi)]
        old=rock.modifiers[0].node_group;old.use_fake_user='V02 solid rock cell' not in old.name
        rock.modifiers[0].node_group=base.boolean_group(relevant,f'GN / V02 solid rock cell {ix}{iy}')
        if not old.users:bpy.data.node_groups.remove(old)
        rock['cavity_networks']=[int(o['network_id']) for o in relevant]
        if rock.data.materials:rock.data.materials[0]=mat
    for k,v in p.items():
        ctrl[k]=v
        lo,hi=fields.LIMITS[k]
        ctrl.id_properties_ui(k).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description='Volume field setting. Update Cave Volumes keeps the original centreline graph.')
    ctrl['GENERATOR_SCRIPT']=str(ROOT/'upgrade_volumes.py');ctrl['FROZEN_GRAPH_SHA256']=graph_hash
    ctrl['VOLUME_TARGET_SCOPE']='Local cave regions; measured occupancy is reported separately'
    main['Middle cave generator']=str(ROOT/'upgrade_volumes.py');main['Middle graph policy']='Original graph frozen: 194 nodes, 206 edges, 20 cycles. Volume updates do not replan.'
    main['Volume occupancy policy']='Cave Volume is a local soft target; global and local measured fractions are separate.'
    assert verify_graph()==graph_hash
    (ROOT/'volume_fields.json').write_text(json.dumps(report,indent=2))
    for fn in ('volume_fields.py','upgrade_volumes.py','volume_controls.py'):
        path=ROOT/fn
        if path.exists():
            text=bpy.data.texts.get(fn)
            if text:text.clear();text.write(path.read_text(encoding='utf-8'))
            else:text=bpy.data.texts.load(str(path))
            text.use_module=False
    # Retain the old source text for reference, but prevent its old UI being mistaken for this version.
    legacy=bpy.data.texts.get('middle_controls.py')
    if legacy:legacy.name='legacy_middle_controls_v01.py';legacy.use_module=False
    if save:bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend'))
    log('Volume update saved',round(time.time()-started,1),'seconds');return report

if __name__=='__main__':update()
