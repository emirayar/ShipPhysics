"""Measure a fixed 400m corridor envelope around the immutable graph, not a fitted box."""
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import upgrade_volumes as u
from upgrade_volumes import node,link,object_info,group

def measure(volume_function):
    st=u.state();g=u.fields.load_graph();coll=bpy.data.collections.new('QA / Local volume measurement');bpy.data.scenes[u.MAIN].collection.children.link(coll)
    objects=[]
    # Regions remain 400m around the original paths at every cave scale.
    ng,gi,go=group('QA / Fixed 400m cave-region reference')
    all_curves=node(ng,'GeometryNodeJoinGeometry')
    for net in g['networks']:
        oi=object_info(ng,bpy.data.objects[st['objects'][str(net['id'])]['paths']]);link(ng,oi,'Geometry',all_curves,'Geometry')
    profile=node(ng,'GeometryNodeCurvePrimitiveCircle');profile.inputs['Resolution'].default_value=24;profile.inputs['Radius'].default_value=400
    radius=node(ng,'GeometryNodeSetCurveRadius');radius.inputs['Radius'].default_value=1;link(ng,all_curves,'Geometry',radius,'Curve')
    tube=node(ng,'GeometryNodeCurveToMesh');tube.inputs['Fill Caps'].default_value=True;tube.inputs['Scale'].default_value=1
    link(ng,radius,'Curve',tube,'Curve');link(ng,profile,'Curve',tube,'Profile Curve')
    sdf=u.sdf_surface(ng,tube,'Mesh',30,1)
    cube=node(ng,'GeometryNodeMeshCube');cube.inputs['Size'].default_value=(10000,10000,1420)
    tr=node(ng,'GeometryNodeTransform');tr.inputs['Translation'].default_value=(0,0,-1060);link(ng,cube,'Mesh',tr,'Geometry')
    clip=node(ng,'GeometryNodeMeshBoolean');clip.operation='INTERSECT';clip.solver='MANIFOLD'
    link(ng,sdf,'Mesh',clip,'Mesh');link(ng,tr,'Geometry',clip,'Mesh');link(ng,clip,'Mesh',go,'Geometry')
    region=u.base.mesh_obj('QA fixed region',[],[],coll);region.modifiers.new('REFERENCE_ENVELOPE','NODES').node_group=ng;objects.append(region)
    ng2,gi,go=group('QA / Actual union of all cavity volumes');union=node(ng2,'GeometryNodeMeshBoolean');union.operation='UNION';union.solver='MANIFOLD'
    for net in g['networks']:
        oi=object_info(ng2,bpy.data.objects[st['objects'][str(net['id'])]['void']]);link(ng2,oi,'Geometry',union,'Mesh')
    link(ng2,union,'Mesh',go,'Geometry')
    cavities=u.base.mesh_obj('QA cavity union',[],[],coll);cavities.modifiers.new('ACTUAL_UNION','NODES').node_group=ng2;objects.append(cavities)
    ng3,gi,go=group('QA / Void inside fixed region');a=object_info(ng3,region);b=object_info(ng3,cavities)
    intersection=node(ng3,'GeometryNodeMeshBoolean');intersection.operation='INTERSECT';intersection.solver='MANIFOLD'
    link(ng3,a,'Geometry',intersection,'Mesh');link(ng3,b,'Geometry',intersection,'Mesh');link(ng3,intersection,'Mesh',go,'Geometry')
    local=u.base.mesh_obj('QA local void',[],[],coll);local.modifiers.new('LOCAL_VOID','NODES').node_group=ng3;objects.append(local)
    deps=bpy.context.evaluated_depsgraph_get();values={}
    for name,obj in (('fixed_400m_region_volume_m3',region),('cavity_union_volume_m3',cavities),('cavity_within_local_region_m3',local)):
        ev=obj.evaluated_get(deps);me=ev.to_mesh();values[name]=volume_function(me);ev.to_mesh_clear();print('[QA REGION]',name,values[name],flush=True)
    values['local_void_fraction']=values['cavity_within_local_region_m3']/values['fixed_400m_region_volume_m3']
    values['definition']='Union of 400m-radius envelopes around the original centreline graph, clipped to z -1770..-350m; fixed independently of cave scale. Reference voxel size 30m.'
    for obj in objects:bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(coll)
    return values
