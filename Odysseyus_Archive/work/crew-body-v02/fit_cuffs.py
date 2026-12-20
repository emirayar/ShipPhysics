import bpy,bmesh,math
from mathutils import Vector
r=bpy.data.objects['Crew_RIG'];s=bpy.context.scene;body=bpy.data.collections['CREW | Export meshes']
s.frame_set(1);r.data.pose_position='REST'
source=open(r'C:\Users\emira\Documents\ChatGPT\Odysseyus\work\crew-body-v02\revise_body.py',encoding='utf-8').read()
exec(source[source.index('def objmesh'):source.index('# All garment')])
target=bpy.data.objects['Jacket | continuous workwear']
for side,sgn in [('L',1),('R',-1)]:
    for n in ['Cuff.','Wrist tape.']:
        o=bpy.data.objects.get(n+side)
        if o:bpy.data.objects.remove(o,do_unlink=True)
    bone=r.data.bones['Hand.'+side];wr=bone.head_local;d=(bone.tail_local-wr).normalized();p=Vector((0,-1,0));p=(p-d*p.dot(d)).normalized();u=sgn*d.cross(p).normalized()
    for name,lo,hi,mat,off in [('Fitted sleeve cuff',-.043,-.003,'02 | Marine navy twill',.0018),('Sewn wrist tape',-.059,-.052,'05 | Muted reflective tape',.001)]:
        verts=[];faces=[];weights=[]
        for j in range(6):
            c=wr+d*(lo+(hi-lo)*j/5)
            for i in range(32):
                a=2*math.pi*i/32;guess=c+u*.052*math.cos(a)+p*.046*math.sin(a)
                ok,co,no,idx=target.closest_point_on_mesh(guess)
                if not ok:raise RuntimeError('Cuff projection')
                verts.append(co+no*off);weights.append({'Forearm.'+side:1})
        for j in range(5):
            for i in range(32):a=j*32+i;b=j*32+(i+1)%32;faces.append((a,b,b+32,a+32))
        o=objmesh(name+'.'+side,verts,faces,[bpy.data.materials[mat]],weights);armature(o)
        md=o.modifiers.new('Follow sleeve surface','SHRINKWRAP');md.target=target;md.wrap_method='NEAREST_SURFACEPOINT';md.wrap_mode='ABOVE_SURFACE';md.offset=off
        md=o.modifiers.new('Fabric thickness','SOLIDIFY');md.thickness=.0007;md.offset=-1
        o['cloth_target']=target.name;o['surface_offset_m']=off;uv(o)
r.data.pose_position='POSE';s.frame_set(1);s.camera=bpy.data.objects['CAM | Crew three quarter'];s.render.resolution_x=1200;s.render.resolution_y=1200
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
result={'fitted_cuffs':True}
