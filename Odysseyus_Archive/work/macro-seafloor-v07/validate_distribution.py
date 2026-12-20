"""Validate actual world-wide macro relief, seed layout, controls and bounds."""
import bpy,sys,json,time,hashlib,ast
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v03'))
import validate_secondary as v
report={'checks':[],'failures':[]};start=time.time()
final=ROOT/'Odysseyus_Macro_Seafloor_v07.blend'
digest=hashlib.sha256(final.read_bytes()).hexdigest()
obj=bpy.data.objects['MACRO_SEAFLOOR'];full=v.snapshot(obj,True)
v.check(report,'V07_actually_loaded',Path(bpy.data.filepath).resolve()==final.resolve())
v.check(report,'single_macro_mesh',full['mesh_objects']==['MACRO_SEAFLOOR'])
v.check(report,'no_secondary_controls',not any(k.startswith('Secondary') for k in full['controls']))
v.check(report,'no_secondary_or_southwest_special_groups',not any(g.name.startswith(('12 /','13 /','14 /')) or g.get('southwest_macro_expansion') for g in bpy.data.node_groups))
v.check(report,'no_reserved_flat_region',np.count_nonzero(v.values(full,'sediment_plain'))==0)
v.bounds(report,full,'full')
v.check(report,'same_grid_topology',full['vertices']==801**2 and full['faces']==800**2)
expected=json.loads((ROOT/'source_changes.json').read_text())['preserved_controls']
v.check(report,'user_controls_preserved',full['controls']==expected)


def distribution(snap,label):
    xyz=snap['coords'];stats=[]
    for row in range(4):
        for col in range(4):
            mask=(xyz[:,0]>=-5000+col*2500)&(xyz[:,0]<=-2500+col*2500)&(xyz[:,1]>=-5000+row*2500)&(xyz[:,1]<=-2500+row*2500)
            z=xyz[mask,2]
            p05,p95=np.percentile(z,[5,95])
            stats.append({'row':row,'col':col,'relief_p95_p05_m':float(p95-p05),
                          'high_fraction':float(np.mean(z>-175)),'low_fraction':float(np.mean(z<-285))})
    v.check(report,label+'_all_16_regions_have_major_relief',all(s['relief_p95_p05_m']>110 for s in stats),regions=stats)
    sw=(xyz[:,0]<-1000)&(xyz[:,1]<0);z=xyz[sw,2]
    v.check(report,label+'_southwest_contains_high_and_low_landforms',np.mean(z>-175)>.1 and np.mean(z<-285)>.04,
            high_fraction=float(np.mean(z>-175)),low_fraction=float(np.mean(z<-285)))


distribution(full,'full')
v.set_value(obj,'Resolution',201);normal=v.snapshot(obj)
distribution(normal,'seed_'+str(full['controls']['WORLD_SEED']))
sw=(normal['coords'][:,0]<-1000)&(normal['coords'][:,1]<0)
for seed in [full['controls']['WORLD_SEED']+1,full['controls']['WORLD_SEED']+17]:
    v.set_value(obj,'WORLD_SEED',seed);other=v.snapshot(obj)
    distribution(other,'seed_'+str(seed));v.bounds(report,other,'seed_'+str(seed))
    delta=other['coords'][sw,2]-normal['coords'][sw,2]
    # Crossings of high/low classes prove macro layout changes, not cap noise.
    a=normal['coords'][sw,2]>-175;b=other['coords'][sw,2]>-175
    v.check(report,'seed_'+str(seed)+'_changes_southwest_macro_layout',np.mean(a!=b)>.10,
            changed_class_fraction=float(np.mean(a!=b)),height_change_rms_m=float(np.sqrt(np.mean(delta**2))))
v.set_value(obj,'WORLD_SEED',full['controls']['WORLD_SEED']);again=v.snapshot(obj)
v.check(report,'seed_repeat_is_exact',normal['coordinates_sha256']==again['coordinates_sha256'])
for key in ('Plateau Density','Canyon Density','Valley Density','Trench Density','Terrain Roughness'):
    original=full['controls'][key];v.set_value(obj,key,0.);off=v.snapshot(obj)
    v.check(report,key+'_control_works',np.max(np.abs(off['coords'][:,2]-normal['coords'][:,2]))>1.)
    v.set_value(obj,key,original)
v.set_value(obj,'Transition Strength',1.);transition=v.snapshot(obj)
v.bounds(report,transition,'transition_enabled')
v.check(report,'transition_opens_canyon_mouths',transition['faces']!=normal['faces'],normal_faces=normal['faces'],enabled_faces=transition['faces'],max_mouth=float(v.values(transition,'transition_mouth').max()))
v.set_value(obj,'Transition Strength',0.)
v.set_value(obj,'World Size',4000.);scaled=v.snapshot(obj)
lo=scaled['coords'].min(axis=0);hi=scaled['coords'].max(axis=0)
v.check(report,'world_size_changes_extent',np.allclose(lo[:2],[-2000,-2000]) and np.allclose(hi[:2],[2000,2000]))
v.check(report,'world_size_preserves_relative_macro_relief',np.allclose(scaled['coords'][:,2],normal['coords'][:,2],atol=.3))
v.check(report,'saved_file_unchanged',hashlib.sha256(final.read_bytes()).hexdigest()==digest)
report.update(passed=not report['failures'],duration_seconds=round(time.time()-start,2),vertices=full['vertices'],faces=full['faces'],controls=full['controls'])
(ROOT/'validation_v07.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('DISTRIBUTION_VALIDATION',json.dumps({'passed':report['passed'],'failures':report['failures'],'checks':len(report['checks'])}),flush=True)
assert report['passed'],report['failures']
# Read-only overview of the saved delivery at its full resolution.
bpy.ops.wm.open_mainfile(filepath=str(final));scene=bpy.context.scene
scene.camera=bpy.data.objects['REVIEW_01 / true-scale overview'];scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
sh=scene.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='SINGLE';sh.single_color=(.34,.47,.49)
sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True;sh.background_type='WORLD';scene.world.color=(.055,.065,.075)
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(ROOT/'Macro_Overview_v07.png')
bpy.ops.render.render(write_still=True)
