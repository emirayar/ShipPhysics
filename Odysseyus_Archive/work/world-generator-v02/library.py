import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
from kernel import Config,BIOMES
ROOT=Path(__file__).resolve().parent


def collection(name,parent=None):
    c=bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c

def node(g,t,name=None):
    n=g.nodes.new(t)
    if name:n.label=name
    return n

def group(name,inputs):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for name,typ,default in inputs:
        s=g.interface.new_socket(name=name,in_out='INPUT',socket_type=typ)
        if default is not None:s.default_value=default
    a=node(g,'NodeGroupInput'); b=node(g,'NodeGroupOutput');a.location=(-600,0);b.location=(650,0)
    return g,a,b

def layout(g):
    for i,n in enumerate(g.nodes):
        if n.bl_idname not in ['NodeGroupInput','NodeGroupOutput']:n.location=(-360+(i%5)*220,-160*(i//5))

def attr(g,name):
    a=node(g,'GeometryNodeInputNamedAttribute',name);a.data_type='FLOAT';a.inputs['Name'].default_value=name
    return a.outputs['Attribute']

def mul(g,a,b):
    m=node(g,'ShaderNodeMath');m.operation='MULTIPLY'
    for i,v in enumerate((a,b)):
        if isinstance(v,(float,int)):m.inputs[i].default_value=v
        else:g.links.new(v,m.inputs[i])
    return m.outputs[0]

def assets():
    # Append only actual existing models; studio geometry never enters scatter inputs.
    bank=bpy.data.collections.new('ASSET_LIBRARY / existing models / unlinked from world')
    cats={k:bpy.data.collections.new('INPUT_'+k) for k in ['coral_upper','coral_lower','plants_upper','plants_lower','neralit','rocks']}
    for c in cats.values():bank.children.link(c)
    paths=[('upper-shelf-life/revision_v02/Odysseyus_UpperShelfLife_v02.blend','USL_'),
           ('lower-garden-life/Odysseyus_LowerGardenLife_v01.blend','LGL_'),
           ('bush-life/Odysseyus_BushLife_v02.blend','BSH_'),
           ('neralit/Odysseyus_Neralit_Mineral_v02.blend','NER_')]
    inventory=[]
    for rel,prefix in paths:
        path=ROOT.parent/rel
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):
            dst.objects=[n for n in src.objects if n.startswith(prefix)]
        for o in dst.objects:
            if o.type!='MESH':continue
            o.location=(0,0,0);o.rotation_euler=(0,0,0);o.parent=None
            if prefix=='NER_':cat='neralit'
            elif prefix=='LGL_':cat='coral_lower'
            elif prefix=='BSH_':cat='plants_upper' if 'Upper' in o.name else 'plants_lower'
            else:cat='plants_upper' if 'Algae' in o.name else 'coral_upper'
            cats[cat].objects.link(o)
            # Collapse existing modifiers into source geometry before making LOD derivatives.
            temp=bpy.context.scene.collection
            temp.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
            bpy.ops.object.convert(target='MESH');o.select_set(False)
            for lod,ratio in [(1,.45),(2,.12),(3,.035)]:
                dup=o.copy();dup.data=o.data.copy();temp.objects.link(dup)
                dup.name=o.name+f'_LOD{lod}';bpy.context.view_layer.objects.active=dup;dup.select_set(True)
                dec=dup.modifiers.new('Derived existing asset LOD','DECIMATE');dec.ratio=ratio
                bpy.ops.object.modifier_apply(modifier=dec.name);dup.select_set(False)
                key=cat+f'_LOD{lod}'
                if key not in cats:
                    cats[key]=bpy.data.collections.new('INPUT_'+key);bank.children.link(cats[key])
                cats[key].objects.link(dup);temp.objects.unlink(dup)
            temp.objects.unlink(o)
            inventory.append({'asset':o.name,'category':cat,'source':str(path),'polygons':len(o.data.polygons)})
    # Reuse the existing placement-study rock; preserve its mesh, normalise display transform only.
    rockpath=ROOT.parent/'upper-shelf-life/revision_v02/Odysseyus_UpperShelfLife_v02.blend'
    with bpy.data.libraries.load(str(rockpath),link=False) as (src,dst):dst.objects=['Placement study rock - not exported']
    rock=dst.objects[0];rock.location=(0,0,0);rock.rotation_euler=(0,0,0);rock.parent=None
    cats['rocks'].objects.link(rock)
    inventory.append({'asset':rock.name,'category':'rocks','source':str(rockpath),'polygons':len(rock.data.polygons)})
    for lod in (1,2,3):cats['rocks_LOD'+str(lod)]=cats['rocks']
    bank.use_fake_user=True
    return cats,inventory

def scatter_group(name,mask,default_collection,rate,scale_range):
    g,a,b=group(name,[('Geometry','NodeSocketGeometry',None),('Seed','NodeSocketInt',849231),
                    ('Density','NodeSocketFloat',1.),('Assets','NodeSocketCollection',default_collection),
                    ('Base Density / m2','NodeSocketFloat',rate)])
    d=node(g,'GeometryNodeDistributePointsOnFaces','Global masks sampled on geological rock surface');d.distribute_method='RANDOM'
    g.links.new(a.outputs['Geometry'],d.inputs['Mesh']);g.links.new(a.outputs['Seed'],d.inputs['Seed'])
    density=mul(g,mul(g,attr(g,mask),a.outputs['Density']),a.outputs['Base Density / m2'])
    g.links.new(density,d.inputs['Density'])
    ci=node(g,'GeometryNodeCollectionInfo','Existing variations / preserve instances');g.links.new(a.outputs['Assets'],ci.inputs['Collection'])
    ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    inst=node(g,'GeometryNodeInstanceOnPoints');inst.inputs['Pick Instance'].default_value=True
    g.links.new(d.outputs['Points'],inst.inputs['Points']);g.links.new(ci.outputs['Instances'],inst.inputs['Instance'])
    g.links.new(d.outputs['Rotation'],inst.inputs['Rotation'])
    rand=node(g,'FunctionNodeRandomValue');rand.data_type='FLOAT';rand.inputs['Min'].default_value=scale_range[0];rand.inputs['Max'].default_value=scale_range[1]
    g.links.new(a.outputs['Seed'],rand.inputs['Seed'])
    # Large deep formations, small upper fragments; depth is evaluated on the sampled points.
    if mask=='neralit':
        mapper=node(g,'ShaderNodeMapRange');mapper.inputs['From Min'].default_value=250;mapper.inputs['From Max'].default_value=2500
        mapper.inputs['To Min'].default_value=.15;mapper.inputs['To Max'].default_value=8
        g.links.new(attr(g,'depth'),mapper.inputs['Value']);s=mul(g,rand.outputs['Value'],mapper.outputs['Result'])
    else:s=rand.outputs['Value']
    g.links.new(s,inst.inputs['Scale'])
    rotate=node(g,'GeometryNodeRotateInstances');g.links.new(inst.outputs['Instances'],rotate.inputs['Instances'])
    rr=node(g,'FunctionNodeRandomValue');rr.data_type='FLOAT_VECTOR';rr.inputs['Min'].default_value=(-.12,-.12,0);rr.inputs['Max'].default_value=(.12,.12,math.tau)
    g.links.new(a.outputs['Seed'],rr.inputs['Seed']);g.links.new(rr.outputs['Value'],rotate.inputs['Rotation'])
    # Small local vertical offset beds minerals partly into the wall, rather than hovering.
    translate=node(g,'GeometryNodeTranslateInstances');translate.inputs['Local Space'].default_value=True
    translate.inputs['Translation'].default_value=(0,0,-.12 if mask=='neralit' else -.015)
    g.links.new(rotate.outputs['Instances'],translate.inputs['Instances']);g.links.new(translate.outputs['Instances'],b.inputs['Geometry'])
    layout(g);return g

def make_nodes(cats,mat,cfg):
    # Cached implicit topology is intentionally upstream of GN; every module below has a real operation.
    modules=[]
    for name,attribute in [('Terrain Generator','depth'),('Geological Generator','rock_type'),('Fault Generator','fault_density'),('Cave Generator','curvature'),('Biome Generator','life_density'),('Hydrothermal Generator','hydrothermal'),('Landmark Generator','neralit_density'),('Cell Generator','geological_activity')]:
        g,a,b=group(name,[('Geometry','NodeSocketGeometry',None),('Influence','NodeSocketFloat',1.)])
        st=node(g,'GeometryNodeStoreNamedAttribute','Expose global cached field / topology regenerated by panel');st.data_type='FLOAT';st.domain='POINT';st.inputs['Name'].default_value=attribute
        g.links.new(a.outputs['Geometry'],st.inputs['Geometry']);g.links.new(mul(g,attr(g,attribute),a.outputs['Influence']),st.inputs['Value']);g.links.new(st.outputs['Geometry'],b.inputs['Geometry']);layout(g);modules.append(g)
    inputs=[('Geometry','NodeSocketGeometry',None),('Seed','NodeSocketInt',cfg.seed),('Coral Density','NodeSocketFloat',1.),('Plant Density','NodeSocketFloat',1.),('Rock Density','NodeSocketFloat',1.),('Neralit Density','NodeSocketFloat',1.),('Viewport Scatter','NodeSocketFloat',1.)]
    g,a,b=group('WORLD_GENERATOR',inputs);chain=a.outputs['Geometry']
    for module in modules:
        n=node(g,'GeometryNodeGroup');n.node_tree=module;g.links.new(chain,n.inputs['Geometry']);chain=n.outputs['Geometry']
    sm=node(g,'GeometryNodeSetMaterial');sm.inputs['Material'].default_value=mat;g.links.new(chain,sm.inputs['Geometry'])
    join=node(g,'GeometryNodeJoinGeometry');g.links.new(sm.outputs['Geometry'],join.inputs['Geometry'])
    specs=[('Coral Generator / Upper','coral_upper','Coral Density',.125,(.6,1.7)),('Coral Generator / Lower','coral_lower','Coral Density',.05,(1.2,4.5)),
           ('Plant Generator / Upper','plants_upper','Plant Density',.2,(.5,1.6)),('Plant Generator / Lower','plants_lower','Plant Density',.1,(1.,3.5)),
           ('Rock Generator','rocks','Rock Density',.003,(.8,9.)),('Neralit Generator','neralit','Neralit Density',.1,(.5,1.7))]
    for title,key,control,rate,sizes in specs:
        module=scatter_group(title,key,cats[key+'_LOD2'],rate,sizes)
        n=node(g,'GeometryNodeGroup');n.node_tree=module;g.links.new(chain,n.inputs['Geometry']);g.links.new(a.outputs['Seed'],n.inputs['Seed'])
        g.links.new(mul(g,a.outputs[control],a.outputs['Viewport Scatter']),n.inputs['Density']);g.links.new(n.outputs['Geometry'],join.inputs['Geometry'])
    g.links.new(join.outputs['Geometry'],b.inputs['Geometry']);layout(g)
    g['architecture']='Hybrid: seeded implicit topology cache + live Geometry Nodes surface distribution. Use Neralit panel to rebuild geology.'
    return g

def mesh_object(name,v,f,n,masks,c,mat):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
    o=bpy.data.objects.new(name,mesh);c.objects.link(o);mesh.materials.append(mat)
    for name,vals in masks.items():
        if name=='color':
            a=mesh.color_attributes.new(name='biome_color',type='FLOAT_COLOR',domain='POINT');rgba=np.column_stack([vals,np.ones(len(vals))]);a.data.foreach_set('color',rgba.ravel())
        else:
            a=mesh.attributes.new(name=name,type='FLOAT',domain='POINT');a.data.foreach_set('value',np.asarray(vals,dtype=np.float32))
    for p in mesh.polygons:p.use_smooth=True
    mesh.normals_split_custom_set_from_vertices(n.tolist())
    return o

def build_cell(w,ix,iy,step,parent,mat,gn,scatter=.005):
    cid=f'CELL_{ix:02}_{iy:02}';c=collection(cid,parent)
    v,f,n,m=w.mesh(ix,iy,step)
    depths=-v[f,2].mean(axis=1)
    for layer,sel in [('Upper',depths<350),('Middle',(depths>=350)&(depths<1550)),('Lower',depths>=1550)]:
        ff=f[sel]
        if not len(ff):continue
        ids,inv=np.unique(ff,return_inverse=True)
        o=mesh_object(cid+' / '+layer,v[ids],inv.reshape(-1,3),n[ids],{k:val[ids] for k,val in m.items()},c,mat)
        mod=o.modifiers.new('WORLD_GENERATOR / live instancing','NODES');mod.node_group=gn
        for item in gn.interface.items_tree:
            if item.item_type=='SOCKET' and item.in_out=='INPUT' and item.name=='Viewport Scatter':getattr(mod.properties.inputs,item.identifier).value=scatter
            if item.item_type=='SOCKET' and item.in_out=='INPUT' and item.name=='Seed':getattr(mod.properties.inputs,item.identifier).value=w.c.seed
        o['Cell ID']=cid;o['Seed']=w.c.seed;o['Layer']=layer;o['Voxel Step']=step
    meta={'Cell ID':cid,'Seed':w.c.seed,'Biome':BIOMES[int(np.bincount(m['biome_id'].astype(int)).argmax())],
          'Depth Range':[float(-v[:,2].max()),float(-v[:,2].min())],
          'Neralit Density':float(m['neralit_density'].mean()),'Geological Activity':float(m['geological_activity'].mean()),
          'Fault Density':float(m['fault_density'].mean()),'Cave Density':sum(1 for a,b,r in w.caves if -5000+ix*1000-r<a[0]<-4000+ix*1000+r and -5000+iy*1000-r<a[1]<-4000+iy*1000+r),
          'Life Density':float(m['life_density'].mean()),'Vertices':len(v),'Triangles':len(f),'Step':step,
          'sha256':hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()}
    for k,val in meta.items():c[k]=val
    return c,meta

def camera(scene,name,pos,target,ortho=0):
    data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
    o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    data.clip_end=50000
    if ortho:data.type='ORTHO';data.ortho_scale=ortho
    scene.camera=o;return o
