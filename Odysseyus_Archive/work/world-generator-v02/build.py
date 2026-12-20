import bpy,sys,json,math,argparse,time
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from fields import World,Config
from library import assets,make_nodes,mesh_object,collection,camera,build_cell

def geology_material():
    mat=bpy.data.materials.new('V02 / glacial bedrock and sediment');mat.use_nodes=True
    n=mat.node_tree.nodes;l=mat.node_tree.links;p=n.get('Principled BSDF');p.inputs['Roughness'].default_value=.88
    a=n.new('ShaderNodeAttribute');a.attribute_name='biome_color'
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=.65;tex.inputs['Detail'].default_value=4;tex.inputs['Roughness'].default_value=.75
    co=n.new('ShaderNodeTexCoord');l.new(co.outputs['Object'],tex.inputs['Vector'])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.45;l.new(a.outputs['Color'],mix.inputs[1]);l.new(tex.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
    fine=n.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=5.5;fine.inputs['Detail'].default_value=3;l.new(co.outputs['Object'],fine.inputs['Vector'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.16;l.new(fine.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
    mat.diffuse_color=(.095,.14,.16,1);return mat

def rock_material():
    mat=bpy.data.materials.new('V02 / fractured basalt rock');mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links;p=n.get('Principled BSDF');p.inputs['Roughness'].default_value=.86
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=2.1;tex.inputs['Detail'].default_value=5
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.025,.045,.055,1);ramp.color_ramp.elements[1].color=(.19,.25,.26,1);l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.5;bump.inputs['Distance'].default_value=.12;l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
    mat.diffuse_color=(.10,.15,.17,1);return mat

def set_input(mod,name,value):
    for i in mod.node_group.interface.items_tree:
        if i.item_type=='SOCKET' and i.in_out=='INPUT' and i.name==name:getattr(mod.properties.inputs,i.identifier).value=value

def modify_scatter(gn,cats):
    for n in gn.nodes:
        if n.bl_idname=='GeometryNodeGroup' and 'Assets' in n.inputs:
            key=n.inputs['Assets'].default_value.name.removeprefix('INPUT_').split('_LOD')[0]
            n.inputs['Assets'].default_value=cats[key+'_LOD1']
            rates={'coral_upper':.32,'coral_lower':.18,'plants_upper':.7,'plants_lower':.30,'neralit':.035,'rocks':.003}
            n.inputs['Base Density / m2'].default_value=rates[key]
            subgroup=n.node_tree;gi=next(t for t in subgroup.nodes if t.bl_idname=='NodeGroupInput')
            inst=next(t for t in subgroup.nodes if t.bl_idname=='GeometryNodeInstanceOnPoints')
            rv=subgroup.nodes.new('FunctionNodeRandomValue');rv.data_type='INT';rv.inputs['Min'].default_value=0;rv.inputs['Max'].default_value=len(cats[key].objects)-1
            subgroup.links.new(gi.outputs['Seed'],rv.inputs['Seed']);subgroup.links.new(rv.outputs['Value'],inst.inputs['Instance Index'])
            if key=='neralit':
                for t in subgroup.nodes:
                    if t.bl_idname=='ShaderNodeMapRange':t.inputs['To Max'].default_value=3.
            if key=='rocks':
                for t in subgroup.nodes:
                    if t.bl_idname=='FunctionNodeRandomValue' and t.data_type=='FLOAT':t.inputs['Min'].default_value=.25;t.inputs['Max'].default_value=2.7
            if key in ['coral_lower','plants_lower']:
                for t in subgroup.nodes:
                    if t.bl_idname=='FunctionNodeRandomValue' and t.data_type=='FLOAT':t.inputs['Min'].default_value=.6;t.inputs['Max'].default_value=1.7
    return gn

def water(scene,center,upper):
    # A local physical water volume for review cameras; not a giant opaque world cube.
    c=collection('WATER / optical preview',scene.collection)
    v=[(center[0]+sx*450,center[1]+sy*450,center[2]+sz*250) for sx,sy,sz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me=bpy.data.meshes.new('Water volume');me.from_pydata(v,[],f);o=bpy.data.objects.new('Water / particulate attenuation',me);c.objects.link(o);o.display_type='WIRE'
    mat=bpy.data.materials.new('Polar water / '+('upper' if upper else 'lower'));mat.use_nodes=True;n=mat.node_tree.nodes;n.clear();l=mat.node_tree.links
    output=n.new('ShaderNodeOutputMaterial');vol=n.new('ShaderNodeVolumePrincipled');vol.inputs['Color'].default_value=(.16,.39,.43,1);vol.inputs['Density'].default_value=.011 if upper else .007
    vol.inputs['Anisotropy'].default_value=.35;l.new(vol.outputs['Volume'],output.inputs['Volume']);me.materials.append(mat)
    o.hide_set(True) # viewport stays navigable; camera render retains water.

def lighting(scene,p,upper):
    world=bpy.data.worlds.new(scene.name+' ocean ambient');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.25,.31,1);world.node_tree.nodes['Background'].inputs[1].default_value=.22 if upper else .13;scene.world=world
    for name,offset,power,color,size in [('Soft overhead',(0,0,35),18000 if upper else 24000,(.40,.72,.80),65),('Side glancing',(-25,20,14),11000,(.24,.50,.66),30),('Front fill',(5,-18,12),6500,(.58,.72,.78),25)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.color=color;data.shape='DISK';data.size=size
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=p+np.array(offset);o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()

def choose_sites(w):
    rng=np.random.default_rng(w.c.seed+517)
    hx,hy,_=w.hydro[0];x=hx+rng.uniform(-420,420,6000);y=hy+rng.uniform(-420,420,6000)
    def rank(x,y,layer):
        fn=w.upper if layer=='Upper' else w.floor;d=fn(x,y);e=1
        n=np.column_stack([(fn(x+e,y)-fn(x-e,y))/2,(fn(x,y+e)-fn(x,y-e))/2,np.ones(len(x))]);n/=np.linalg.norm(n,axis=1,keepdims=True)
        p=np.column_stack([x,y,-d]);m=w.masks(p,n);score=m['life_density']*(.1+m['neralit_density'])*n[:,2]**8
        score[w.field(p)>1]=0
        if layer=='Upper':score=m['life_density']*n[:,2]**8*(w.field(p)<1)
        j=score.argmax();return p[j]
    lower=rank(x,y,'Lower')
    x=rng.uniform(-3000,3000,10000);y=rng.uniform(-3000,3000,10000);upper=rank(x,y,'Upper')
    return {'Upper':upper,'Lower':lower}

def detail_scene(w,layer,p,gn,mat):
    scene=bpy.data.scenes.new('01 / UPPER cold shelf' if layer=='Upper' else '02 / LOWER living mineral garden');bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    c=collection(layer+' / real scale 240 m habitat')
    v,f,n,m=w.patch(p[0],p[1],layer,size=240,step=1.)
    o=mesh_object(layer+' / geological surface / 1 m detail',v,f,n,m,c,mat);o['Layer']=layer;o['global_seed']=w.c.seed
    mod=o.modifiers.new('WORLD_GENERATOR / visible asset ecology','NODES');mod.node_group=gn
    set_input(mod,'Seed',w.c.seed);set_input(mod,'Viewport Scatter',1.4 if layer=='Lower' else 1.)
    # Broader continuous context, with a hole occupied by the high resolution habitat.
    vv,ff,nn,mm=w.patch(p[0],p[1],layer,size=1200,step=12)
    center=vv[ff].mean(axis=1);keep=(np.abs(center[:,0]-p[0])>=120)|(np.abs(center[:,1]-p[1])>=120)
    mesh_object(layer+' / surrounding geological context',vv,ff[keep],nn,mm,c,mat)
    # Camera sits at human-scale height, so sub-metre plants are visibly present.
    fn=w.upper if layer=='Upper' else w.floor
    cp=p+np.array([15,-33,0] if layer=='Lower' else [9,-19,0]);cp[2]=-float(fn(cp[0],cp[1]))+(14. if layer=='Lower' else 2.5)
    target=p+np.array([-1,8,1.5]);cam=camera(scene,layer+' / immersive inspection camera',cp,target);cam.data.lens=25;cam.data.clip_start=.05
    lighting(scene,p,layer=='Upper');water(scene,p,layer=='Upper')
    scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.8
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/(layer+'_Immersive.png'))
    scene['neralit_config']=json.dumps(w.c.__dict__);scene['generator_root']=str(ROOT);scene['preview_location']=p.tolist()
    return scene

def main():
    global ROOT
    script_root=ROOT
    ap=argparse.ArgumentParser();ap.add_argument('--world',action='store_true');ap.add_argument('--render',action='store_true');ap.add_argument('--seed',type=int,default=849231);ap.add_argument('--output',default=str(ROOT));args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    ROOT=Path(args.output).resolve();ROOT.mkdir(parents=True,exist_ok=True)
    assert not bpy.data.filepath,'Run in a separate factory-startup process'
    for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
    overview=bpy.context.scene;overview.name='00 / WORLD 10km / geological structure'
    w=World(Config(seed=args.seed));cats,inventory=assets();mat=geology_material();rm=rock_material()
    for o in cats['rocks'].objects:o.data.materials.clear();o.data.materials.append(rm)
    gn=modify_scatter(make_nodes(cats,mat,w.c),cats);sites=choose_sites(w)
    scenes=[]
    for layer,p in sites.items():
        print('DETAIL_SITE',layer,p.tolist(),flush=True);scenes.append(detail_scene(w,layer,p,gn,mat))
    if args.world:
        bpy.context.window.scene=overview;root=collection('WORLD / 100 independently generated cells');metadata=[]
        for x in range(10):
            for y in range(10):
                c,meta=build_cell(w,x,y,50,root,mat,gn,scatter=.0006);metadata.append(meta);print('WORLD_CELL',x,y,meta['Triangles'],flush=True)
        (ROOT/'cells.json').write_text(json.dumps(metadata,indent=2),encoding='utf8')
        overview.unit_settings.system='METRIC';overview['neralit_config']=json.dumps(w.c.__dict__);overview['generator_root']=str(ROOT)
        camera(overview,'Geological survey camera',(10500,-12000,9500),(0,0,-2300),16000)
        overview.world=bpy.data.worlds.new('Overview ambient');overview.world.color=(.2,.2,.2)
        for o in root.all_objects:
            if 'Cell ID' in o:
                x,y=map(int,o['Cell ID'].split('_')[1:]);o.hide_render=x>=5 and y<5 and o['Layer']!='Lower';o.hide_set(o.hide_render)
    # Default opens the lower ecosystem, not a remote kilometre-scale slab.
    bpy.context.window.scene=scenes[-1]
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.clip_end=20000;sp.region_3d.view_perspective='CAMERA';sp.shading.type='MATERIAL';sp.shading.use_scene_world=False;sp.shading.studiolight_rotate_z=.4
    for fn in ['fields.py','build.py','controls.py','kernel.py','library.py']:
        p=script_root/fn
        if p.exists():bpy.data.texts.load(str(p))
    for s in bpy.data.scenes:s['generator_root']=str(script_root)
    (ROOT/'asset_bindings.json').write_text(json.dumps(inventory,indent=2),encoding='utf8')
    (ROOT/'sites.json').write_text(json.dumps({k:v.tolist() for k,v in sites.items()},indent=2),encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Neralit_World_v02.blend'))
    if args.render:
        for s in scenes:
            bpy.context.window.scene=s;bpy.ops.render.render(write_still=True);print('RENDER_DONE',s.name,flush=True)
    print('V02_COMPLETE',flush=True)

if __name__=='__main__':main()
