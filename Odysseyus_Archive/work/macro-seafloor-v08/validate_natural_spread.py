"""Actual mesh comparison with V06, seeded layout checks, matched review renders."""
import bpy,sys,json,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v03'))
import validate_secondary as v
report={'checks':[],'failures':[]};start=time.time()
final=ROOT/'Odysseyus_Macro_Seafloor_v08.blend';reference=ROOT/'inputs'/'Natural_before_spread.blend'
obj=bpy.data.objects['MACRO_SEAFLOOR'];enabled=v.snapshot(obj,True)
saved_hash=hashlib.sha256(final.read_bytes()).hexdigest()
v.bounds(report,enabled,'full')
v.check(report,'single_mesh',enabled['mesh_objects']==['MACRO_SEAFLOOR'])
v.check(report,'no_cellular_nodes',not any(n.bl_idname=='ShaderNodeTexVoronoi' for g in bpy.data.node_groups for n in g.nodes))
v.check(report,'no_secondary_layer',not any(g.name.startswith(('12 /','13 /','14 /')) for g in bpy.data.node_groups))
v.set_value(obj,'Regional Spread',0.);disabled=v.snapshot(obj)
bpy.ops.wm.open_mainfile(filepath=str(reference));obj=bpy.data.objects['MACRO_SEAFLOOR'];old=v.snapshot(obj,True)
v.check(report,'zero_spread_exactly_restores_natural_reference',disabled['coordinates_sha256']==old['coordinates_sha256'])
v.check(report,'same_XY',np.array_equal(enabled['coords'][:,:2],old['coords'][:,:2]))
for key in ('starts','totals','loops'):v.check(report,'same_topology_'+key,np.array_equal(enabled[key],old[key]))
xyz=old['coords'];delta=enabled['coords'][:,2]-xyz[:,2]
primary=(v.values(old,'rock_exposure')>.8)|(v.values(old,'canyon_depth')>90)|(v.values(old,'portal_province')>.001)
v.check(report,'original_primary_shapes_preserved',np.max(abs(delta[primary]))<.02,vertices=int(primary.sum()),max_change_m=float(np.max(abs(delta[primary]))))
sw=(xyz[:,0]<-1000)&(xyz[:,1]<1000)
previous_empty=sw&(v.values(old,'rock_exposure')<.12)&(v.values(old,'canyon_depth')<12)
z=enabled['coords'][previous_empty,2];dz=delta[previous_empty]
v.check(report,'formerly_empty_southwest_has_new_major_uplifts',np.mean(dz>40)>.08,fraction=float(np.mean(dz>40)),max_uplift_m=float(dz.max()))
v.check(report,'formerly_empty_southwest_has_new_valleys',np.mean(dz<-20)>.04,fraction=float(np.mean(dz<-20)),max_lowering_m=float(dz.min()))
v.check(report,'southwest_contains_major_relief',np.percentile(z,95)-np.percentile(z,5)>130,percentile_relief_m=float(np.percentile(z,95)-np.percentile(z,5)))
for key,value in old['controls'].items():v.check(report,'preserved_control_'+key,enabled['controls'][key]==value)
np.savez_compressed(ROOT/'comparison.npz',before=xyz,after=enabled['coords'],primary=primary)


def render(name):
    scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
    scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview']
    scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
    sh=scene.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='SINGLE';sh.single_color=(.34,.47,.49)
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True;sh.background_type='WORLD';scene.world.color=(.055,.065,.075)
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/name)
    bpy.ops.render.render(write_still=True)


bpy.ops.wm.open_mainfile(filepath=str(final));obj=bpy.data.objects['MACRO_SEAFLOOR']
v.set_value(obj,'Resolution',201);normal=v.snapshot(obj)
for seed in [enabled['controls']['WORLD_SEED']+1,enabled['controls']['WORLD_SEED']+17]:
    v.set_value(obj,'WORLD_SEED',seed);other=v.snapshot(obj)
    v.bounds(report,other,'seed_'+str(seed))
    mask=(other['coords'][:,0]<-1000)&(other['coords'][:,1]<1000)
    change=np.mean((other['coords'][mask,2]>-175)!=(normal['coords'][mask,2]>-175))
    v.check(report,'seed_'+str(seed)+'_changes_southwest_macro_placement',change>.04,changed_class_fraction=float(change))
    v.check(report,'seed_'+str(seed)+'_southwest_has_relief',np.ptp(other['coords'][mask,2])>150)
v.set_value(obj,'WORLD_SEED',enabled['controls']['WORLD_SEED']);restored=v.snapshot(obj)
v.check(report,'seed_deterministic',restored['coordinates_sha256']==normal['coordinates_sha256'])
v.set_value(obj,'Transition Strength',1.);portals=v.snapshot(obj);v.bounds(report,portals,'transitions')
v.check(report,'original_transition_system_works',portals['faces']!=normal['faces'])
v.check(report,'saved_file_unchanged',hashlib.sha256(final.read_bytes()).hexdigest()==saved_hash)
report.update(passed=not report['failures'],duration_seconds=round(time.time()-start,2),vertices=enabled['vertices'],faces=enabled['faces'],controls=enabled['controls'])
(ROOT/'validation_v08.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('NATURAL_VALIDATION',json.dumps({'passed':report['passed'],'failures':report['failures'],'checks':len(report['checks'])}),flush=True)
# Render even a failed candidate so iteration can inspect the real geometry.
bpy.ops.wm.open_mainfile(filepath=str(final));render('Natural_Overview_v08.png')
if not (ROOT/'Natural_Reference_v06.png').exists():
    bpy.ops.wm.open_mainfile(filepath=str(reference));render('Natural_Reference_v06.png')
