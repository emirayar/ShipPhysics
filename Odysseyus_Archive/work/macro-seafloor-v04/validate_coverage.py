"""Read-only saved-file mesh comparison and full-coverage regression checks."""
import bpy, sys, json, hashlib, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'macro-seafloor-v03'))
from validate_secondary import snapshot, set_value, controls, values, bounds, check
start = time.time()
final = ROOT / 'Odysseyus_Macro_Seafloor_v04.blend'
source = ROOT / 'inputs' / 'Active_V03_before_full_coverage.blend'
report = {'checks':[], 'failures':[], 'loaded_blend':bpy.data.filepath}
original_bytes = hashlib.sha256(final.read_bytes()).hexdigest()
obj = bpy.data.objects['MACRO_SEAFLOOR']
current = snapshot(obj, True)
check(report, 'final_file_loaded', Path(bpy.data.filepath).resolve() == final.resolve())
bounds(report, current, 'final')
check(report, 'one_terrain_mesh', current['mesh_objects'] == ['MACRO_SEAFLOOR'])
zone = values(current, 'GEOLOGY_ZONE'); density = values(current, 'secondary_density')
check(report, 'no_quiet_exclusion_zone', np.all(zone >= 1), quiet_vertices=int((zone == 0).sum()))
check(report, 'continuous_positive_density_everywhere', np.all(density >= .7999),
      minimum=float(density.min()), maximum=float(density.max()))
bpy.ops.wm.open_mainfile(filepath=str(source))
obj = bpy.data.objects['MACRO_SEAFLOOR']
source_settings = controls(obj)
set_value(obj, 'Secondary Strength', 1.)
old = snapshot(obj, True)
check(report, 'same_XY', np.array_equal(current['coords'][:,:2], old['coords'][:,:2]))
for key in ('loops','starts','totals'):
    check(report, 'same_topology_' + key, np.array_equal(current[key], old[key]))
protected = values(old, 'primary_protection') >= .99999
check(report, 'primary_geology_exact', np.array_equal(current['coords'][protected], old['coords'][protected]),
      protected_vertices=int(protected.sum()))
for name in ('TRANSITION_CANDIDATE','transition_mouth','portal_province','canyon_depth','fault_density'):
    check(report, 'preserved_' + name, np.array_equal(values(current, name), values(old, name)))
for name, value in source_settings.items():
    expected = 1. if name == 'Secondary Strength' else value
    check(report, 'setting_' + name, current['controls'][name] == expected)
quiet = (values(old,'GEOLOGY_ZONE') == 0) & ~protected
new_delta = values(current,'secondary_delta_m')
old_delta = values(old,'secondary_delta_m')
new_rms = float(np.sqrt(np.mean(new_delta[quiet]**2)))
old_rms = float(np.sqrt(np.mean(old_delta[quiet]**2)))
check(report, 'former_quiet_regions_have_geological_relief', new_rms > old_rms * 2 and new_rms > 2,
      old_rms_m=old_rms, new_rms_m=new_rms, vertices=int(quiet.sum()))
# Check actual displacement across 1km cells, ignoring already geological protected vertices.
v = current['coords']; cells=[]
for iy in range(10):
    for ix in range(10):
        mask=(v[:,0]>=-5000+ix*1000)&(v[:,0]<-4000+ix*1000)&(v[:,1]>=-5000+iy*1000)&(v[:,1]<-4000+iy*1000)&(values(current,'primary_protection')<.1)
        if mask.sum() >= 100:
            cells.append(float(np.sqrt(np.mean(new_delta[mask]**2))))
check(report, 'relief_in_every_eligible_1km_cell', len(cells)>0 and min(cells)>.5,
      eligible_cells=len(cells),minimum_rms_m=min(cells))
np.savez_compressed(ROOT/'coverage_comparison.npz', before=old['coords'], after=current['coords'],
                    old_zone=values(old,'GEOLOGY_ZONE'), density=density, protection=values(current,'primary_protection'))
# Parameter checks at lower resolution; saved deliverable is never changed.
set_value(obj,'Resolution',201);set_value(obj,'Secondary Strength',0.)
base = snapshot(obj)
bpy.ops.wm.open_mainfile(filepath=str(final));obj=bpy.data.objects['MACRO_SEAFLOOR']
set_value(obj,'Resolution',201);set_value(obj,'Secondary Strength',0.)
disabled=snapshot(obj)
check(report,'zero_strength_returns_same_macro', np.array_equal(base['coords'],disabled['coords']))
set_value(obj,'Secondary Strength',1.);normal=snapshot(obj)
set_value(obj,'Secondary Density',0.);low=snapshot(obj)
check(report,'zero_density_keeps_full_coverage', np.all(values(low,'secondary_density')>.5) and np.all(values(low,'GEOLOGY_ZONE')>=1))
check(report,'density_control_changes_relief', not np.array_equal(normal['coords'],low['coords']))
set_value(obj,'Secondary Density',current['controls']['Secondary Density'])
seed=current['controls']['WORLD_SEED'];set_value(obj,'WORLD_SEED',seed+1);changed=snapshot(obj)
check(report,'seed_changes_geometry',normal['coordinates_sha256']!=changed['coordinates_sha256'])
check(report,'alternate_seed_full_coverage',np.all(values(changed,'GEOLOGY_ZONE')>=1) and np.all(values(changed,'secondary_density')>=.7999))
bounds(report,changed,'alternate_seed')
set_value(obj,'WORLD_SEED',seed);restored=snapshot(obj)
check(report,'seed_deterministic',normal['coordinates_sha256']==restored['coordinates_sha256'])
check(report,'saved_file_unchanged',hashlib.sha256(final.read_bytes()).hexdigest()==original_bytes)
report.update(passed=not report['failures'], duration_seconds=round(time.time()-start,2), controls=current['controls'],
              vertices=current['vertices'],faces=current['faces'],delta_minmax_m=[float(new_delta.min()),float(new_delta.max())])
(ROOT/'validation_v04.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('COVERAGE_VALIDATION',json.dumps(report),flush=True)
assert report['passed'], report['failures']
