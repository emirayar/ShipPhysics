"""Render a real rock-cut cavern interior; leave useful cameras and the volume review."""
import bpy,sys,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector,Euler
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import upgrade_volumes as u
def log(*x):print('[PRESENT]',*x,flush=True)
def run():
    fields=json.loads((ROOT/'volume_fields.json').read_text());scene=bpy.data.scenes[u.MAIN]
    candidates=[(s['diameter'],n['id'],s) for n in fields['networks'] for s in n['chambers'] if s['role']=='CORE' and -1400<s['position'][2]<-900]
    _,nid,ch=max(candidates,key=lambda x:x[0]);q=Vector(ch['position']);axes=Vector(ch['axes']);rot=Euler(ch['rotation']).to_matrix()
    camera=bpy.data.objects.get('VOLUME V02 / cavern interior')
    reviewcoll=bpy.data.collections['MIDDLE / 90 / review cameras']
    location=q+rot@Vector((-.38*axes.x,-.17*axes.y,-.10*axes.z));target=q+rot@Vector((.48*axes.x,.10*axes.y,-.05*axes.z))
    if not camera:camera=u.base.camera('VOLUME V02 / cavern interior',location,target,reviewcoll)
    camera.location=location;camera.rotation_euler=(target-location).to_track_quat('-Z','Y').to_euler();camera.data.type='PERSP';camera.data.lens=18;scene.camera=camera
    # Lights are inspection tools only, not props or cave assets.
    for old in bpy.data.objects:
        if old.type=='LIGHT' and old.name.startswith('MIDDLE / Inspection light'):old.hide_render=True
    for i,(offset,power,color) in enumerate([((-.10,-.08,.13),340000,(.72,.83,1)),((.42,.1,.0),440000,(1,.83,.64)),((-.45,.12,-.06),180000,(.65,.78,1))]):
        name=f'VOLUME V02 / inspection light {i}';light=bpy.data.objects.get(name)
        if not light:
            data=bpy.data.lights.new(name,'POINT');light=bpy.data.objects.new(name,data);reviewcoll.objects.link(light)
        light.location=q+rot@Vector(tuple(offset[j]*axes[j] for j in range(3)));light.data.energy=power;light.data.color=color;light.data.shadow_soft_size=18
    # Validate that the review camera is inside the actual cavity boundary.
    deps=bpy.context.evaluated_depsgraph_get();ev=bpy.data.objects[f'MIDDLE / VOID {nid:02}'].evaluated_get(deps);me=ev.to_mesh()
    bvh=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
    loc,n,idx,d=bvh.find_nearest(location);assert (location-loc).dot(n)<0,'Interior camera outside the void';ev.to_mesh_clear()
    # Confirm a real solid rock Boolean at the camera's tile, with its optional contact faces.
    ix=max(0,min(4,int((q.x+5000)//2000)));iy=max(0,min(4,int((q.y+5000)//2000)))
    rock=bpy.data.objects[f'MIDDLE / ROCK {ix}{iy}'];mod=rock.modifiers[0]
    sock=next(s for s in mod.node_group.interface.items_tree if s.item_type=='SOCKET' and s.name=='Include Upper Contact Surface' and s.in_out=='INPUT')
    getattr(mod.properties.inputs,sock.identifier).value=True
    rock.update_tag(refresh={'OBJECT','DATA'});bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get();ev=rock.evaluated_get(deps);me=ev.to_mesh()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bad=sum(not e.is_manifold for e in bm.edges);rockvol=bm.calc_volume(signed=True);bm.free()
    rock_report={'rock':rock.name,'faces':len(me.polygons),'nonmanifold_edges_closed_export':bad,'signed_volume_m3':rockvol,'interior_camera_clearance_m':d,'network':nid,'chamber_nominal_size_m':ch['diameter']}
    ev.to_mesh_clear();getattr(mod.properties.inputs,sock.identifier).value=False
    rock.update_tag(refresh={'OBJECT','DATA'});bpy.context.view_layer.update()
    (ROOT/'interior_validation.json').write_text(json.dumps(rock_report,indent=2));log('Real rock Boolean validation',rock_report)
    assert bad==0,'Rock subtraction is not manifold'
    upper=bpy.data.objects['MACRO_SEAFLOOR'];ev=upper.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    upper_bvh=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);checks=[]
    for net in u.fields.load_graph()['networks']:
        entry=net['entrance']
        if not entry:continue
        x,y,z=entry['position'];hit,normal,index,distance=upper_bvh.ray_cast(Vector((x,y,100)),Vector((0,0,-1)),2500)
        checks.append({'network':net['id'],'upper_mouth_open':hit is None,'at_original_local_minimum':entry['topographic_local_minimum']})
    ev.to_mesh_clear();rock_report['entrance_checks']=checks
    (ROOT/'interior_validation.json').write_text(json.dumps(rock_report,indent=2));assert all(c['upper_mouth_open'] for c in checks),'A surface mouth is closed'
    scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.render.resolution_x=1280;scene.render.resolution_y=850;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/'Cavern_Interior.png')
    scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.07,.10,.14,1);bg.inputs['Strength'].default_value=.08
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0
    log('Rendering actual carved rock interior');bpy.ops.render.render(write_still=True,scene=scene.name)
    # Detailed positive volume view, explicitly an inspection of empty space.
    review=bpy.data.scenes[u.REVIEW];cam=review.camera;previous=(cam.location.copy(),cam.rotation_euler.copy(),cam.data.ortho_scale)
    net=fields['networks'][nid];xyz=np.array([p for e in net['paths'] for p in e['points']]);centre=Vector((xyz.min(0)+xyz.max(0))/2)
    cam.location=centre+Vector((3100,-4300,3400));cam.rotation_euler=(centre-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=4500
    for obj in review.objects:
        if obj.name.startswith('CAVE REVIEW / network '):obj.hide_render=obj.name!=f'CAVE REVIEW / network {nid:02}'
    review.render.filepath=str(ROOT/'Cave_Network_Detail.png');bpy.ops.render.render(write_still=True,scene=review.name)
    for obj in review.objects:
        if obj.name.startswith('CAVE REVIEW / network '):obj.hide_render=False
    cam.location,cam.rotation_euler,cam.data.ortho_scale=previous
    if bpy.context.window:bpy.context.window.scene=review
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend'));log('SAVED DELIVERY')
if __name__=='__main__':run()
