"""Verify the original mask removal, not added geometry or global-only seed change."""
import bpy,sys,json,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'macro-seafloor-v03'))
import validate_secondary as v
final=ROOT/'Odysseyus_Macro_Seafloor_v06.blend'
source=ROOT.parent/'macro-seafloor-v05'/'inputs'/'Active_V04_before_macro_revision.blend'
r={'checks':[],'failures':[]};start=time.time()
h=hashlib.sha256(final.read_bytes()).hexdigest()
obj=bpy.data.objects['MACRO_SEAFLOOR'];full=v.snapshot(obj,True)
v.check(r,'V06_loaded',Path(bpy.data.filepath).resolve()==final.resolve())
v.bounds(r,full,'full_resolution')
v.check(r,'zero_reserved_sediment_all_vertices',np.count_nonzero(v.values(full,'sediment_plain'))==0)
v.check(r,'no_secondary_groups',not any(g.name.startswith(('12 /','13 /','14 /')) for g in bpy.data.node_groups))
v.check(r,'no_V05_macro_extension',not bpy.data.node_groups['08 / Structural amplification - existing terrain'].get('southwest_macro_expansion') and not any(s.name=='Macro expansion' for s in bpy.data.node_groups['08 / Structural amplification - existing terrain'].interface.items_tree))
master=obj.modifiers['WORLD_GENERATOR'].node_group
region=next(n for n in master.nodes if n.type=='GROUP' and n.node_tree.name.startswith('02 /'))
output=next(n for n in region.node_tree.nodes if n.type=='GROUP_OUTPUT')
v.check(r,'reserve_field_removed',not output.inputs['Sediment'].is_linked and output.inputs['Sediment'].default_value==0.)
v.check(r,'secondary_controls_removed',not any(k.startswith('Secondary') or k=='Sediment Variation' for k in full['controls']))
bpy.ops.wm.open_mainfile(filepath=str(source));obj=bpy.data.objects['MACRO_SEAFLOOR']
v.set_value(obj,'Secondary Strength',0.);old=v.snapshot(obj,True)
v.check(r,'same_XY',np.array_equal(full['coords'][:,:2],old['coords'][:,:2]))
for key in ('starts','totals','loops'):v.check(r,'same_topology_'+key,np.array_equal(full[key],old[key]))
for key,val in full['controls'].items():v.check(r,'preserved_'+key,val==old['controls'][key])
reserved=v.values(old,'sediment_plain')>.5
delta=full['coords'][:,2]-old['coords'][:,2]
v.check(r,'previous_reserved_area_now_uses_geology',np.max(np.abs(delta[reserved]))>1,
        old_reserved_vertices=int(reserved.sum()),changed_vertices=int((np.abs(delta[reserved])>.01).sum()),
        rms_change_m=float(np.sqrt(np.mean(delta[reserved]**2))),delta_minmax_m=[float(delta[reserved].min()),float(delta[reserved].max())])
# Confirm the SAME original structural group, rather than hidden new formations.
old_struct=bpy.data.node_groups['08 / Structural amplification - existing terrain']
old_signature=([(n.name,n.bl_idname) for n in old_struct.nodes],[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in old_struct.links])
bpy.ops.wm.open_mainfile(filepath=str(final));obj=bpy.data.objects['MACRO_SEAFLOOR']
struct=bpy.data.node_groups['08 / Structural amplification - existing terrain']
signature=([(n.name,n.bl_idname) for n in struct.nodes],[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in struct.links])
v.check(r,'original_structural_graph_unchanged',signature==old_signature)
v.set_value(obj,'Resolution',201);normal=v.snapshot(obj)
xy=normal['coords'][:,:2];sw=(xy[:,0]<-1000)&(xy[:,1]<0)
for seed in [full['controls']['WORLD_SEED']+1,full['controls']['WORLD_SEED']+17]:
    v.set_value(obj,'WORLD_SEED',seed);other=v.snapshot(obj)
    v.bounds(r,other,'seed_'+str(seed))
    v.check(r,'seed_'+str(seed)+'_no_reserved_flat_area',np.count_nonzero(v.values(other,'sediment_plain'))==0)
    difference=other['coords'][sw,2]-normal['coords'][sw,2]
    v.check(r,'seed_'+str(seed)+'_changes_southwest_itself',np.sqrt(np.mean(difference**2))>1,
            southwest_rms_height_change_m=float(np.sqrt(np.mean(difference**2))))
v.set_value(obj,'WORLD_SEED',full['controls']['WORLD_SEED']);again=v.snapshot(obj)
v.check(r,'seed_deterministic',again['coordinates_sha256']==normal['coordinates_sha256'])
v.check(r,'saved_blend_unchanged',hashlib.sha256(final.read_bytes()).hexdigest()==h)
r.update(passed=not r['failures'],duration_seconds=round(time.time()-start,2),controls=full['controls'],vertices=full['vertices'])
(ROOT/'validation_v06.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print('RESERVE_VALIDATION',json.dumps(r),flush=True)
assert r['passed'],r['failures']
