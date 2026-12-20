import bpy,sys,json
from pathlib import Path
import numpy as np
ROOT=Path(bpy.context.scene['generator_root']);sys.path.insert(0,str(ROOT))
from geology import World,Config,COLORS
from build_world import camera
from world_tools import register,set_input
scene=bpy.context.scene;w=World(Config(**json.loads(scene['neralit_config'])))
register()
for n in bpy.data.node_groups['WORLD_GENERATOR'].nodes:
    if n.bl_idname=='GeometryNodeGroup' and n.node_tree.name in ['Rock Generator','Neralit Generator']:
        n.inputs['Base Density / m2'].default_value=.003 if n.node_tree.name=='Rock Generator' else .1
for fn in ['geology.py','build_world.py','world_tools.py','validate_world.py']:
    text=bpy.data.texts.get(fn)
    if text:text.clear();text.write((ROOT/fn).read_text(encoding='utf8'))
    else:bpy.data.texts.load(str(ROOT/fn))
readme=bpy.data.texts.get('START_HERE.txt') or bpy.data.texts.new('START_HERE.txt')
readme.clear();readme.write('NERALIT WORLD / 849231\n100 cells, metres, Z up, sea level 0.\n\nThe default view is a geological cutaway. The complete meshes remain in CELL collections.\nRun world_tools.py once from Text Editor with Alt-P to enable the Neralit sidebar.\nSeed and geological settings require Regenerate World. Cell rebuild preserves the current global settings.\nWORLD_GENERATOR modifiers control live instancing. Viewport Scatter defaults to 0.005.\nAssets are existing appended models; INPUT_* collections select variations and LOD.\n\nArchitecture: CPU implicit geology + cached global masks + live Geometry Nodes distribution.\n50 m preview lattice; LOD0 export 25 m. Features below the sampling pitch are not guaranteed.\nSee external README.md for export, masks, limitations and validation.\n')
# Fix numerical collection cache refresh before setting the cutaway visibility.
bpy.context.view_layer.update()
for o in scene.objects:
    if 'Layer' not in o:continue
    x,y=map(int,o['Cell ID'].split('_')[1:]);hidden=x>=5 and y<5 and o['Layer']!='Lower'
    o.hide_set(hidden);o.hide_render=hidden
scene.render.filepath=str(ROOT/'World_Cutaway.png')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Neralit_World_849231.blend'))

# Save actual global diagnostic maps, not a painted concept image.
out=ROOT/'maps';out.mkdir(exist_ok=True)
u=np.linspace(-5000,5000,401);x,y=np.meshgrid(u,u);x=x.ravel();y=y.ravel();d=w.floor(x,y)
e=10.;dx=(w.floor(x+e,y)-w.floor(x-e,y))/(2*e);dy=(w.floor(x,y+e)-w.floor(x,y-e))/(2*e)
n=np.column_stack([dx,dy,np.ones(len(x))]);n/=np.linalg.norm(n,axis=1,keepdims=True)
m=w.masks(np.column_stack([x,y,-d]),n)
maps={'Lower_Biomes':m['color'],'Fault_Density':w.fault(x,y),'Hydrothermal':m['hydrothermal'],
      'Neralit_Density':m['neralit_density'],'Life_Density':m['life_density'],'Depth':(d-2000)/4000}
for name,values in maps.items():
    if values.ndim==1:
        values=np.clip(values,0,1);values=np.column_stack([values,values*.7+.07,.15+values*.25])
    im=bpy.data.images.new(name,width=401,height=401);im.pixels=np.column_stack([values,np.ones(len(values))]).astype(np.float32).ravel();im.filepath_raw=str(out/(name+'.png'));im.file_format='PNG';im.save();bpy.data.images.remove(im)

if '--views' in sys.argv:
    # Lower world survey, with the roof hidden to inspect geological composition.
    for o in scene.objects:
        if 'Layer' in o:o.hide_render=o['Layer']!='Lower';o.hide_set(o.hide_render)
    camera(scene,'Lower world survey',(10800,-13700,9500),(0,0,-3000),14500)
    scene.render.filepath=str(ROOT/'Lower_World.png');bpy.ops.render.render(write_still=True)
    # Choose a genuinely high-life, mineral-bearing floor patch from the calculated fields.
    score=m['life_density']*(.05+m['neralit_density'])*np.clip(n[:,2],0,1)
    i=int(np.argmax(score));p=np.array([x[i],y[i],-d[i]])
    # Focus scatter only within this cell; no scene is saved after these preview changes.
    ix=int((p[0]+5000)//1000);iy=int((p[1]+5000)//1000)
    for o in scene.objects:
        if 'Cell ID' in o:
            near=o['Cell ID']==f'CELL_{ix:02}_{iy:02}' and o['Layer']=='Lower'
            if near:
                set_input(o.modifiers[0],'Viewport Scatter',2.)
    camera(scene,'Lower mineral garden detail',p+np.array([80,-130,65]),p+np.array([0,0,10]))
    scene.camera.data.lens=38
    lamp=bpy.data.lights.new('Local underwater survey illumination','AREA');lamp.energy=250000;lamp.shape='DISK';lamp.size=200
    obj=bpy.data.objects.new(lamp.name,lamp);scene.collection.objects.link(obj);obj.location=p+np.array([20,-30,120])
    scene.render.filepath=str(ROOT/'Lower_Garden_Detail.png');scene.cycles.samples=24;bpy.ops.render.render(write_still=True)
    (ROOT/'preview_locations.json').write_text(json.dumps({'lower_garden':p.tolist(),'cell':[ix,iy],'note':'Survey lighting; close preview uses locally increased scatter; no ocean optical simulation.'},indent=2),encoding='utf8')
print('FINISHED_WORLD',flush=True)
