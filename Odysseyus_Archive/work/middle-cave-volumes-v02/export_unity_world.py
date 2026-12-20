"""Export evaluated playable surfaces, in metre-scale Unity coordinates, as chunked mesh payloads."""
import bpy,json,struct,hashlib,time
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parent;OUT=ROOT.parent/'unity-world-preview-v02'/'export';OUT.mkdir(parents=True,exist_ok=True)
def log(*x):print('[UNITY EXPORT]',*x,flush=True)
main=bpy.data.scenes['MIDDLE / Upper preserved + natural cave networks'];bpy.context.window.scene=main
deps=bpy.context.evaluated_depsgraph_get();manifest={'source':bpy.data.filepath,'axis_mapping':'Unity (x,y,z) = Blender (x,z,y), reversed triangle winding','metres_per_unit':1,'meshes':[],'landmarks':[]}
def write_mesh(name,xyz,normals,tri,origin,kind):
    used,indices=np.unique(tri.ravel(),return_inverse=True)
    verts=xyz[used][:,[0,2,1]].astype(np.float32);norm=normals[used][:,[0,2,1]].astype(np.float32)
    origin=np.array(origin,np.float32);verts-=origin
    indices=indices.reshape(-1,3)[:,[0,2,1]].astype(np.int32).ravel()
    path=OUT/(name+'.meshbin')
    with path.open('wb') as f:
        f.write(b'ODWMESH2');f.write(struct.pack('<ii',len(verts),len(indices)));f.write(verts.tobytes());f.write(norm.tobytes());f.write(indices.tobytes())
    info={'name':name,'file':str(path),'kind':kind,'origin':origin.tolist(),'vertices':len(verts),'triangles':len(indices)//3,'min':(verts.min(0)+origin).tolist(),'max':(verts.max(0)+origin).tolist(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest['meshes'].append(info);log(name,info['vertices'],info['triangles'])

for obj in [bpy.data.objects['MACRO_SEAFLOOR']]+sorted([o for o in bpy.data.objects if o.name.startswith('MIDDLE / ROCK ')],key=lambda o:o.name):
    ev=obj.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles()
    xyz=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',xyz.ravel())
    normal=np.empty_like(xyz);me.vertex_normals.foreach_get('vector',normal.ravel())
    tri=np.empty((len(me.loop_triangles),3),np.int32);me.loop_triangles.foreach_get('vertices',tri.ravel())
    if obj.name=='MACRO_SEAFLOOR':
        centres=xyz[tri].mean(axis=1);cells=np.clip(((centres[:,:2]+5000)//2000).astype(int),0,4)
        for ix in range(5):
            for iy in range(5):
                selected=tri[(cells[:,0]==ix)&(cells[:,1]==iy)]
                write_mesh(f'Upper_{ix}{iy}',xyz,normal,selected,(-4000+ix*2000,0,-4000+iy*2000),'Upper')
    else:
        ix,iy=map(int,obj.name[-2:]);write_mesh(f'Middle_{ix}{iy}',xyz,normal,tri,(-4000+ix*2000,0,-4000+iy*2000),'Middle')
    ev.to_mesh_clear()
def landmark(name,position,target):
    p=np.array(position,float);direction=np.array(target,float)-p;direction/=np.linalg.norm(direction)
    manifest['landmarks'].append({'name':name,'position':p.tolist(),'forward':direction.tolist()})
landmark('Ship / 60 m vessel',(75,25,-85),(0,6,0))
landmark('10 km world overview',(6500,4800,-6500),(0,-450,0))
g=json.loads((ROOT/'inputs/frozen_graph.json').read_text());entry=g['networks'][5]['entrance']['position'];q=np.array(entry)[[0,2,1]]
landmark('Upper / cave entrance',q+[75,260,-110],q+[0,-70,0])
landmark('Entrance / player scale',q+[0,8,0],q+[0,-80,12])
cam=bpy.data.objects['VOLUME V02 / cavern interior'];p=np.array(cam.location)[[0,2,1]];forward=np.array(cam.rotation_euler.to_matrix()@__import__('mathutils').Vector((0,0,-1)))[[0,2,1]]
landmark('Middle / giant cavern',p,p+forward*300)
manifest['total_vertices']=sum(m['vertices'] for m in manifest['meshes']);manifest['total_triangles']=sum(m['triangles'] for m in manifest['meshes'])
manifest['entrances']=[{'name':str(n['id']),'position':np.array(n['entrance']['position'])[[0,2,1]].tolist()} for n in g['networks'] if n['entrance']]
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2));log('DONE',manifest['total_vertices'],manifest['total_triangles'])
