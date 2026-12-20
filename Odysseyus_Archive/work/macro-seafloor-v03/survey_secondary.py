"""Actual V03 mesh samples and review cameras. No geometry changes."""
import bpy,numpy as np,json,sys,argparse
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--render',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
obj=bpy.data.objects['MACRO_SEAFLOOR'];scene=bpy.context.scene
ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
v=np.empty((len(mesh.vertices),3),np.float32);mesh.vertices.foreach_get('co',v.ravel())
mod=obj.modifiers['WORLD_GENERATOR']
controls={s.name:getattr(mod.properties.inputs,s.identifier).value for s in mod.node_group.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
n=int(controls['Resolution']);size=controls['World Size'];step=size/(n-1)
x=np.linspace(-size/2,size/2,n);y=x.copy()
ix=np.rint((v[:,0]+size/2)/step).astype(int);iy=np.rint((v[:,1]+size/2)/step).astype(int)
order=np.argsort(v[:,2])
def raster(values):
    a=np.full((n,n),np.nan,np.float32);a[iy[order],ix[order]]=values[order];return a
z=raster(v[:,2]);data={'x':x,'y':y,'z':z}
names=['TRANSITION_CANDIDATE','depth_m','slope','curvature','canyon_depth','fault_density','geological_activity',
       'rock_exposure','local_depression','sediment_plain','transition_mouth','portal_province',
       'primary_protection','secondary_density','GEOLOGY_ZONE','secondary_delta_m','secondary_source_z_m',
       'secondary_rock_accent','secondary_side_valley','surface_slope']
for name in names:
    vals=np.empty(len(v),np.float32);mesh.attributes[name].data.foreach_get('value',vals);data[name]=raster(vals)
np.savez_compressed(ROOT/'survey.npz',**data)
valid=np.isfinite(z);zones=data['GEOLOGY_ZONE'];delta=data['secondary_delta_m']
shares={str(k):float(np.mean(zones[valid]==k)) for k in range(4)}
report={'controls':controls,'vertices':len(v),'faces':len(mesh.polygons),'geometry_z_min_m':float(v[:,2].min()),
 'geometry_z_max_m':float(v[:,2].max()),'surface_depth_min_m':float(-np.nanmax(z)),
 'surface_depth_max_m':float(-np.nanmin(z)),'sample_spacing_m':step,'missing_surface_samples':int((~valid).sum()),
 'zone_sample_fractions':shares,'delta_minmax_m':[float(np.nanmin(delta)),float(np.nanmax(delta))],
 'zone_delta_stats':{str(k):{'rms_m':float(np.sqrt(np.mean(delta[(zones==k)&valid]**2))),
    'p95_absolute_m':float(np.percentile(abs(delta[(zones==k)&valid]),95))} for k in range(4)}}
(ROOT/'survey.json').write_text(json.dumps(report,indent=2),encoding='utf8')
ev.to_mesh_clear()
print('SURVEY_COMPLETE',json.dumps(report),flush=True)
if args.render:
    # Fixed western region, independent of the result. Add only a review camera.
    review=bpy.data.collections['90 / REVIEW / cameras and light only']
    cam=bpy.data.objects.get('REVIEW_04 / secondary sediment and low ridges')
    if cam is None:
        cam=bpy.data.objects.new('REVIEW_04 / secondary sediment and low ridges',bpy.data.cameras.new('Secondary geology detail'))
        review.objects.link(cam)
    target=Vector((-2900.,-700.,-225.));cam.location=target+Vector((850.,-1100.,650.))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=43.
    cam.data.clip_start=1.;cam.data.clip_end=40000.
    overview=bpy.data.objects['REVIEW_01 / true-scale overview'];scene.camera=overview
    for name in ['README.md','enrich_secondary.py','survey_secondary.py','plot_secondary.py','validate_secondary.py']:
        path=ROOT/name
        if path.exists():
            t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(path.read_text(encoding='utf8'))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v03.blend'))
    scene.camera=cam;scene.render.resolution_x=1700;scene.render.resolution_y=1100
    scene.render.filepath=str(ROOT/'Secondary_Close_View.png');bpy.ops.render.render(write_still=True)
    print('SECONDARY_CLOSE_RENDERED',flush=True)
