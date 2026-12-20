"""Inspect real V05 geometry against V04 with its rejected secondary layer off."""
import bpy,sys,json,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v03'))
import validate_secondary as v
v.NEW_ATTRIBUTES=v.NEW_ATTRIBUTES+('macro_expansion',)
start=time.time();report={'checks':[],'failures':[]}
final=ROOT/'Odysseyus_Macro_Seafloor_v05.blend'
source=ROOT/'inputs'/'Active_V04_before_macro_revision.blend'
before_hash=hashlib.sha256(final.read_bytes()).hexdigest()
obj=bpy.data.objects['MACRO_SEAFLOOR'];current=v.snapshot(obj,True)
v.check(report,'saved_V05_loaded',Path(bpy.data.filepath).resolve()==final.resolve())
v.check(report,'secondary_groups_removed',not any(g.name.startswith(('12 /','13 /','14 /')) for g in bpy.data.node_groups))
v.check(report,'secondary_controls_removed',not any(k in current['controls'] for k in ('Secondary Strength','Secondary Density','Sediment Variation')))
v.check(report,'secondary_attributes_removed','secondary_delta_m' not in current['attributes'])
v.check(report,'single_terrain',current['mesh_objects']==['MACRO_SEAFLOOR'])
v.bounds(report,current,'V05')
coords=current['coords'];mask=v.values(current,'macro_expansion')
sw=(coords[:,0]<-1200)&(coords[:,1]<500)
v.check(report,'southwest_macro_relief',float(np.ptp(coords[sw,2]))>180,
        vertical_range_m=float(np.ptp(coords[sw,2])),active_vertices=int((mask>.1).sum()))
bpy.ops.wm.open_mainfile(filepath=str(source));obj=bpy.data.objects['MACRO_SEAFLOOR']
old_controls=v.controls(obj)
v.set_value(obj,'Secondary Strength',0.)
old=v.snapshot(obj,True)
v.check(report,'same_XY',np.array_equal(coords[:,:2],old['coords'][:,:2]))
for key in ('loops','starts','totals'):
    v.check(report,'same_topology_'+key,np.array_equal(current[key],old[key]))
east=coords[:,0]>=-700
v.check(report,'central_and_eastern_macro_exact',np.array_equal(coords[east],old['coords'][east]),vertices=int(east.sum()))
delta=coords[:,2]-old['coords'][:,2]
v.check(report,'large_new_uplifts',int(((delta>60)&sw).sum())>15000,vertices=int(((delta>60)&sw).sum()),max_uplift_m=float(delta.max()))
v.check(report,'large_new_depressions',int(((delta<-40)&sw).sum())>3000,vertices=int(((delta<-40)&sw).sum()),max_lowering_m=float(delta.min()))
for key,value in current['controls'].items():v.check(report,'preserved_setting_'+key,value==old_controls[key])
for key in ('transition_mouth','portal_province'):
    v.check(report,'preserved_'+key,np.array_equal(v.values(current,key),v.values(old,key)))
# Keep an inspectable high-resolution evidence set, no synthetic heightfields.
np.savez_compressed(ROOT/'macro_comparison.npz',before=old['coords'],after=coords,expansion=mask)
bpy.ops.wm.open_mainfile(filepath=str(final));obj=bpy.data.objects['MACRO_SEAFLOOR']
v.set_value(obj,'Resolution',201);normal=v.snapshot(obj)
v.set_value(obj,'WORLD_SEED',current['controls']['WORLD_SEED']+1);changed=v.snapshot(obj)
v.check(report,'seed_changes_macro',normal['coordinates_sha256']!=changed['coordinates_sha256'])
v.bounds(report,changed,'other_seed')
v.set_value(obj,'WORLD_SEED',current['controls']['WORLD_SEED']);restored=v.snapshot(obj)
v.check(report,'seed_deterministic',normal['coordinates_sha256']==restored['coordinates_sha256'])
v.set_value(obj,'Plateau Density',0.);no_plateaus=v.snapshot(obj)
v.check(report,'plateau_control_changes_new_uplifts',not np.array_equal(normal['coords'],no_plateaus['coords']))
v.check(report,'saved_file_unchanged',hashlib.sha256(final.read_bytes()).hexdigest()==before_hash)
report.update(passed=not report['failures'],duration_seconds=round(time.time()-start,2),vertices=current['vertices'],faces=current['faces'],controls=current['controls'])
(ROOT/'validation_v05.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('MACRO_VALIDATION',json.dumps(report),flush=True)
assert report['passed'],report['failures']
# Render the saved full-resolution result with the established camera.
bpy.ops.wm.open_mainfile(filepath=str(final))
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview']
scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
sh=scene.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl'
sh.color_type='SINGLE';sh.single_color=(.34,.47,.49)
sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True
sh.background_type='WORLD';scene.world.color=(.055,.065,.075)
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/'Macro_Overview_v05.png')
bpy.ops.render.render(write_still=True)
