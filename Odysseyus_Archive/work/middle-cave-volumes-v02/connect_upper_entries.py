"""Repair V02 surface mouths without replanning the graph or rebuilding cave bodies."""
import bpy,sys,json,math,hashlib,time
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));import upgrade_volumes as u
def log(*x):print('[SURFACE CONNECTION]',*x,flush=True)
def tree(obj,deps):
    ev=obj.evaluated_get(deps);me=ev.to_mesh();out=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[p.vertices[:] for p in me.polygons]);ev.to_mesh_clear();return out
def inside_by_rays(bvh,p):
    votes=[]
    for direction in (Vector((1,.173,.317)).normalized(),Vector((-.21,1,.113)).normalized(),Vector((.21,.27,-1)).normalized()):
        origin=p.copy();count=0
        for step in range(200):
            hit,n,index,d=bvh.ray_cast(origin,direction,30000)
            if hit is None:break
            count+=1;origin=hit+direction*.025
        votes.append(count%2==1)
    return sum(votes)>=2
def opening_samples(upper_tree,graph,fields):
    result=[]
    for net,f in zip(graph['networks'],fields['networks']):
        if not net['entrance']:continue
        path=next(p for p in f['paths'] if p['role']=='ENTRANCE');radius=path['radii'][0];x,y,z=net['entrance']['position']
        # Test a real, finite central cross-section, not just one ray at the minimum.
        probes=[(0,0)]+[(radius*.50*math.cos(a),radius*.50*math.sin(a)) for a in np.linspace(0,math.tau,16,endpoint=False)]
        opened=0;hits=[]
        for dx,dy in probes:
            loc,n,idx,d=upper_tree.ray_cast(Vector((x+dx,y+dy,150)),Vector((0,0,-1)),2500)
            if loc is None:opened+=1
            else:hits.append(list(loc))
        result.append({'network':net['id'],'samples':len(probes),'open_samples':opened,'closed_surface_hits':hits})
    return result

def install():
    graph=u.fields.load_graph();fields=json.loads((ROOT/'volume_fields.json').read_text());state=u.state()
    assert u.verify_graph()==fields['frozen_graph_sha256']
    main=bpy.data.scenes[u.MAIN];bpy.context.window.scene=main
    upper=bpy.data.objects['MACRO_SEAFLOOR'];deps=bpy.context.evaluated_depsgraph_get()
    report={'before':opening_samples(tree(upper,deps),graph,fields),'entrance_extensions':[]}
    log('Before surface aperture tests',[(r['network'],r['open_samples']) for r in report['before']])
    coll=bpy.data.collections[u.PREFIX+'volume field helpers'];cameras=bpy.data.collections['MIDDLE / 90 / review cameras']
    for net,f in zip(graph['networks'],fields['networks']):
        if not net['entrance']:continue
        nid=net['id'];source=bpy.data.objects[state['objects'][str(nid)]['paths']]
        obj=u.curve(f'Entrance radii {nid:02}',f['paths'],coll,source,lambda p:p['role']=='ENTRANCE')
        path=next(p for p in f['paths'] if p['role']=='ENTRANCE');info=u.surface_extension(path)[3];info['network']=nid;report['entrance_extensions'].append(info)
        obj.data.update_tag();obj.update_tag(refresh={'OBJECT','DATA'})
        # Both rock and Upper already reference this same, now fully surface-crossing void.
        q=Vector(net['entrance']['position']);width=path['width'];radius=width*.5
        name=f'VOLUME V02 / Upper entrance {nid:02}';camera=bpy.data.objects.get(name)
        loc=q+Vector((radius*.8,-radius*1.15,max(330,radius*3.8)))
        if not camera:camera=u.base.camera(name,loc,q+Vector((0,0,-35)),cameras,max(140,width*3.6))
        camera.location=loc;camera.rotation_euler=(q+Vector((0,0,-35))-loc).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=max(140,width*3.6)
        log('Extended entrance',nid,'cap',round(info['original_cap_z'],1),'to',round(info['new_cap_z'],1))
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    report['after']=opening_samples(tree(upper,deps),graph,fields)
    report['passages']=[]
    for net in graph['networks']:
        if not net['entrance']:continue
        nid=net['id'];cavity=tree(bpy.data.objects[state['objects'][str(nid)]['void']],deps)
        path=next(e for e in net['edges'] if e['role']=='ENTRANCE');clearances=[];outside=[]
        for xyz in path['points']:
            p=Vector(xyz);loc,n,idx,d=cavity.find_nearest(p);clearances.append(d)
            if (p-loc).dot(n)>.1 and not inside_by_rays(cavity,p):outside.append(xyz)
        x,y,z=net['entrance']['position'];ix=max(0,min(4,int((x+5000)//2000)));iy=max(0,min(4,int((y+5000)//2000)))
        rock=tree(bpy.data.objects[f'MIDDLE / ROCK {ix}{iy}'],deps);hit,n,idx,d=rock.ray_cast(Vector((x,y,150)),Vector((0,0,-1)),2500)
        report['passages'].append({'network':nid,'centreline_points':len(clearances),'minimum_clearance_m':min(clearances),'outside':outside,
            'first_rock_hit_z':hit.z if hit else None,'surface_z':z,'no_rock_lid':hit is None or hit.z<z-20})
    # The uncut Upper generator must remain exactly as before.
    mod=next(m for m in upper.modifiers if m.name.startswith('MIDDLE_ENTRY'));mod.show_viewport=False;bpy.context.view_layer.update()
    ev=upper.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();coords=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',coords.ravel())
    report['upper_coordinates_sha256']=hashlib.sha256(coords.tobytes()).hexdigest();ev.to_mesh_clear();mod.show_viewport=True
    report['graph_sha256']=u.verify_graph()
    report['passed']=all(r['open_samples']==r['samples'] for r in report['after']) and all(r['no_rock_lid'] and not r['outside'] for r in report['passages']) and report['upper_coordinates_sha256']=='d113d51b74208bec9a9d8831d2e227a9cb7f41c7cf208c02a231ee18d88c7616'
    (ROOT/'surface_connection_validation.json').write_text(json.dumps(report,indent=2));log('Validation',report['passed'],report['passages'])
    assert report['passed'],'Inspect the surface connection validation report'
    for fn in ('upgrade_volumes.py','volume_controls.py','connect_upper_entries.py'):
        text=bpy.data.texts.get(fn)
        if text:text.clear();text.write((ROOT/fn).read_text(encoding='utf-8'))
        else:text=bpy.data.texts.load(str(ROOT/fn))
        text.use_module=False
    main.camera=bpy.data.objects['VOLUME V02 / Upper entrance 05'];main.render.engine='BLENDER_WORKBENCH'
    main.display.shading.light='STUDIO';main.display.shading.color_type='MATERIAL';main.display.shading.show_shadows=True
    main.display.shading.show_cavity=True;main.display.shading.cavity_type='BOTH';main.display.shading.background_type='WORLD'
    main.render.resolution_x=1280;main.render.resolution_y=900;main.render.resolution_percentage=100;main.render.image_settings.file_format='PNG'
    for nid in (5,2):
        main.camera=bpy.data.objects[f'VOLUME V02 / Upper entrance {nid:02}'];main.render.filepath=str(ROOT/f'Upper_Entrance_{nid:02}.png')
        bpy.ops.render.render(write_still=True,scene=main.name)
    main.camera=bpy.data.objects['VOLUME V02 / Upper entrance 05']
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Middle_Cave_Volumes_v02.blend'));log('SAVED V02 SURFACE CONNECTIONS')
if __name__=='__main__':install()
