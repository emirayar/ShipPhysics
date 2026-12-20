"""Export real revised mesh samples; keep openings missing instead of filling them."""
import bpy, numpy as np, json, sys, argparse
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--render',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
obj=bpy.data.objects['MACRO_SEAFLOOR'];scene=bpy.context.scene
evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
v=np.empty((len(mesh.vertices),3),np.float32);mesh.vertices.foreach_get('co',v.ravel())
mod=obj.modifiers['WORLD_GENERATOR']
controls={s.name:getattr(mod.properties.inputs,s.identifier).value for s in mod.node_group.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
res=int(controls['Resolution']);size=controls['World Size'];step=size/(res-1)
x=np.linspace(-size/2,size/2,res);y=x.copy()
ix=np.rint((v[:,0]+size/2)/step).astype(int);iy=np.rint((v[:,1]+size/2)/step).astype(int)
assert np.all((ix>=0)&(ix<res)&(iy>=0)&(iy<res))
# Highest mesh vertex at each XY is the original surface/rim. Lower collar vertices
# at the same XY must never overwrite it. Inside missing surface faces remains NaN.
z=np.full((res,res),np.nan,np.float32)
order=np.argsort(v[:,2]);z[iy[order],ix[order]]=v[order,2]
data={'x':x,'y':y,'z':z}
attrs=['TRANSITION_CANDIDATE','depth_m','slope','curvature','canyon_depth','fault_density',
       'geological_activity','rock_exposure','local_depression','sediment_plain','transition_mouth','portal_province']
for name in attrs:
    a=np.empty(len(v),np.float32);mesh.attributes[name].data.foreach_get('value',a)
    grid=np.full((res,res),np.nan,np.float32);grid[iy[order],ix[order]]=a[order];data[name]=grid
np.savez_compressed(ROOT/'survey.npz',**data)
report={'controls':controls,'vertices':len(mesh.vertices),'faces':len(mesh.polygons),
        'world_size_m':size,'surface_depth_min_m':float(-np.nanmax(z)),
        'surface_depth_max_m':float(-np.nanmin(z)),'all_geometry_depth_min_m':float(-v[:,2].max()),
        'all_geometry_depth_max_m':float(-v[:,2].min()),'missing_surface_samples':int(np.isnan(z).sum()),
        'high_candidate_surface_fraction':float(np.nanmean(data['TRANSITION_CANDIDATE']>.65)),
        'sample_spacing_m':step}
(ROOT/'survey.json').write_text(json.dumps(report,indent=2),encoding='utf8')
# Close view uses the high northwestern wall opening; all three are in the maps.
mask=(data['transition_mouth']>.5)&(y[:,None]>1200)&(x[None,:]<-600)&np.isfinite(z)
rows,cols=np.where(mask)
if len(rows):
    tx=float(np.mean(x[cols]));ty=float(np.mean(y[rows]));tz=float(np.mean(z[rows,cols]))
else:tx,ty,tz=0.,-1800.,-320.
cam=bpy.data.objects['REVIEW_03 / trench and bedrock close view']
cam.name='REVIEW_03 / exposed transition mouth'
target=Vector((tx,ty,tz-5.));cam.location=target+Vector((820.,-1200.,880.))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=43.
evaluated.to_mesh_clear()
for name in ['README.md','revise_macro.py','survey_revision.py','validate_revision.py','plot_revision.py']:
    p=ROOT/name
    if p.exists():
        t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write(p.read_text(encoding='utf8'))
overview=bpy.data.objects['REVIEW_01 / true-scale overview'];scene.camera=overview
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Odysseyus_Macro_Seafloor_v02.blend'))
print('SURVEY_SAVED',json.dumps(report),flush=True)
if args.render:
    scene.render.resolution_x=1900;scene.render.resolution_y=1450
    scene.render.filepath=str(ROOT/'Macro_Overview_v02.png');bpy.ops.render.render(write_still=True)
    print('OVERVIEW_RENDERED',flush=True)
    scene.camera=cam;scene.render.resolution_x=1700;scene.render.resolution_y=1100
    scene.render.filepath=str(ROOT/'Transition_Mouth_Close.png');bpy.ops.render.render(write_still=True)
    print('CLOSE_RENDERED',flush=True)
