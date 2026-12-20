"""Read-only measurement of each actual opening lip and its lower boundary."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from validate_revision import snapshot, boundary_components

snap = snapshot(bpy.data.objects['MACRO_SEAFLOOR'], topology=True)
coords, totals, starts, loops = (snap[k] for k in ('coords', 'totals', 'starts', 'loops'))
next_loop = np.arange(len(loops)) + 1
next_loop[starts + totals - 1] = starts
a, b = loops.astype(np.int64), loops[next_loop].astype(np.int64)
count = len(coords)
unique, incidence = np.unique(np.minimum(a,b)*count+np.maximum(a,b), return_counts=True)
boundary = unique[incidence == 1]
components, simple = boundary_components(boundary//count, boundary%count)
xy_keys = np.round(coords[:, :2] * 1000).astype(np.int64)
xy_width = int(xy_keys[:, 0].max() - xy_keys[:, 0].min()) + 1
xy_origin = xy_keys.min(axis=0)
packed_xy = (xy_keys[:, 1]-xy_origin[1])*xy_width + (xy_keys[:, 0]-xy_origin[0])
all_xy, inverse = np.unique(packed_xy, return_inverse=True)
highest_z = np.full(len(all_xy), -np.inf)
np.maximum.at(highest_z, inverse, coords[:,2])
openings = []
for component in components:
    points = coords[component]
    if np.all(np.any(np.abs(np.abs(points[:, :2])-5000) < .025, axis=1)):
        continue
    rim_z = highest_z[inverse[component]]
    bottom_z = points[:,2]
    height = rim_z-bottom_z
    openings.append(dict(centroid_xy_m=points[:,:2].mean(axis=0).tolist(),
        extent_xy_m=np.ptp(points[:,:2], axis=0).tolist(), ring_vertex_count=len(component),
        rim_z_min_m=float(rim_z.min()), rim_z_max_m=float(rim_z.max()),
        rim_depth_min_m=float(-rim_z.max()), rim_depth_max_m=float(-rim_z.min()),
        bottom_depth_min_m=float(-bottom_z.max()), bottom_depth_max_m=float(-bottom_z.min()),
        wall_height_min_m=float(height.min()), wall_height_max_m=float(height.max()),
        wall_height_median_m=float(np.median(height)),
        wall_vertex_fraction_at_least_30m=float(np.mean(height>=30))))
openings.sort(key=lambda item: item['centroid_xy_m'][1], reverse=True)
report = dict(loaded_blend=bpy.data.filepath, coordinates_sha256=snap['coordinates_sha256'],
              measured_openings=len(openings), boundary_loops_closed=simple, openings=openings,
              method='Exact XY pairing of each actual bottom boundary vertex with highest evaluated lip vertex; no geometry changes.')
path = ROOT/'opening_walls.json'
path.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('OPENING_WALL_MEASUREMENTS '+json.dumps(report), flush=True)
