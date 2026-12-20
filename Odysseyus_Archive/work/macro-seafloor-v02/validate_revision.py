"""Read-only evaluated-mesh validation for the preserved v01 -> v02 revision.

Run inside Blender with the final .blend open. Parameter experiments are kept in
memory and restored in finally; this script never saves a .blend file. Intentional
open-bottom transition collars are allowed, but loose/nonmanifold geometry is not.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
OBJECT_NAME = "MACRO_SEAFLOOR"
MODIFIER_NAME = GROUP_NAME = "WORLD_GENERATOR"
TOL = 0.025
REQUIRED_INPUTS = (
    "World Size", "Macro Height", "Canyon Density", "Valley Density",
    "Trench Density", "Plateau Density", "Terrain Roughness", "Fault Influence",
    "Transition Density", "Transition Depth", "Transition Strength",
)
ATTRIBUTES = (
    "TRANSITION_CANDIDATE", "depth_m", "slope", "curvature", "canyon_depth",
    "fault_density", "geological_activity", "rock_exposure", "local_depression",
    "sediment_plain",
)


def args_from_cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected-blend", type=Path)
    p.add_argument("--output", type=Path, default=ROOT / "validation_v02.json")
    p.add_argument("--previous-survey", type=Path,
                   default=ROOT.parent / "macro-seafloor-v01" / "survey.npz")
    p.add_argument("--test-resolution", type=int, default=201)
    tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(tail)


def check(report, name, passed, **details):
    report["checks"].append(dict(name=name, passed=bool(passed), **details))
    if not passed:
        report["failures"].append(name)


def prop(mod, identifier):
    properties = getattr(mod, "properties", None)
    inputs = getattr(properties, "inputs", None) if properties is not None else None
    return getattr(inputs, identifier, None) if inputs is not None else None


def get_value(mod, socket):
    typed = prop(mod, socket.identifier)
    return typed.value if typed is not None else mod.get(socket.identifier, socket.default_value)


def set_value(mod, socket, value):
    typed = prop(mod, socket.identifier)
    if typed is not None:
        typed.value = value
    else:
        mod[socket.identifier] = value


def update(obj):
    obj.update_tag()
    bpy.context.view_layer.update()


def digest(values):
    return hashlib.sha256(np.asarray(values, dtype="<f4").tobytes()).hexdigest()


def snapshot(obj, topology=False):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", coords.ravel())
        matrix = np.asarray(evaluated.matrix_world, dtype=np.float64)
        coords = (coords @ matrix[:3, :3].T + matrix[:3, 3]).astype(np.float32)
        out = dict(coords=coords, vertices=len(mesh.vertices), edges=len(mesh.edges),
                   faces=len(mesh.polygons), coordinates_sha256=digest(coords), attributes={})
        for name in ATTRIBUTES:
            attr = mesh.attributes.get(name)
            if attr is None:
                out["attributes"][name] = None
                continue
            info = dict(domain=attr.domain, data_type=attr.data_type)
            if attr.domain == "POINT" and attr.data_type == "FLOAT":
                values = np.empty(len(attr.data), np.float32)
                attr.data.foreach_get("value", values)
                info.update(values=values, sha256=digest(values))
            out["attributes"][name] = info
        if topology:
            totals = np.empty(len(mesh.polygons), np.int32)
            starts = np.empty(len(mesh.polygons), np.int32)
            loops = np.empty(len(mesh.loops), np.int32)
            mesh.polygons.foreach_get("loop_total", totals)
            mesh.polygons.foreach_get("loop_start", starts)
            mesh.loops.foreach_get("vertex_index", loops)
            out.update(totals=totals, starts=starts, loops=loops)
        return out
    finally:
        evaluated.to_mesh_clear()


def bounds_check(report, snap, label, size=10000):
    coords = snap["coords"]
    finite = bool(len(coords) and np.isfinite(coords).all())
    check(report, label + ".finite_nonempty_geometry", finite, vertices=len(coords))
    if not finite:
        raise RuntimeError("Evaluated mesh contains nonfinite or no coordinates")
    low, high = coords.min(axis=0), coords.max(axis=0)
    check(report, label + ".correct_xy_extent",
          np.allclose(low[:2], [-size/2, -size/2], atol=TOL, rtol=0)
          and np.allclose(high[:2], [size/2, size/2], atol=TOL, rtol=0),
          minimum_xyz_m=low.tolist(), maximum_xyz_m=high.tolist(), expected_size_m=float(size))
    check(report, label + ".first_50m_clear", high[2] <= -50 + TOL,
          minimum_water_clearance_m=float(-high[2]))
    check(report, label + ".maximum_350m_depth", low[2] >= -350 - TOL,
          maximum_depth_m=float(-low[2]))
    return dict(vertices=snap["vertices"], edges=snap["edges"], faces=snap["faces"],
                minimum_xyz_m=low.tolist(), maximum_xyz_m=high.tolist(),
                coordinates_sha256=snap["coordinates_sha256"],
                height_percentiles_m=np.percentile(coords[:, 2], [0, 5, 50, 95, 100]).tolist())


def boundary_components(a, b):
    adjacency = {}
    for start, end in zip(a.tolist(), b.tolist()):
        adjacency.setdefault(start, []).append(end)
        adjacency.setdefault(end, []).append(start)
    unseen = set(adjacency)
    components = []
    while unseen:
        stack = [unseen.pop()]
        component = []
        while stack:
            current = stack.pop()
            component.append(current)
            for other in adjacency[current]:
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
        components.append(np.asarray(component, np.int64))
    return components, all(len(neighbors) == 2 for neighbors in adjacency.values())


def topology_check(report, snap, size, transition_depth):
    coords, totals, starts, loops = (snap[key] for key in ("coords", "totals", "starts", "loops"))
    face_index = np.repeat(np.arange(len(totals)), totals)
    next_loop = np.arange(len(loops)) + 1
    next_loop[starts + totals - 1] = starts
    a, b = loops.astype(np.int64), loops[next_loop].astype(np.int64)
    vertex_count = len(coords)
    keys = np.minimum(a, b) * vertex_count + np.maximum(a, b)
    unique, inverse, incidence = np.unique(keys, return_inverse=True, return_counts=True)
    check(report, "topology.no_nonmanifold_edges", np.all(incidence <= 2),
          edges_with_more_than_two_faces=int(np.sum(incidence > 2)))
    check(report, "topology.no_loose_vertices_or_edges",
          len(np.unique(loops)) == vertex_count and len(unique) == snap["edges"],
          unused_vertices=vertex_count - len(np.unique(loops)),
          loose_edges=snap["edges"] - len(unique))
    check(report, "topology.no_collapsed_edges", np.all(a != b),
          collapsed_edge_loops=int(np.sum(a == b)))
    orientation = np.bincount(inverse, weights=np.where(a < b, 1, -1), minlength=len(unique))
    check(report, "topology.consistent_shared_edge_winding",
          np.all(orientation[incidence == 2] == 0),
          inconsistently_oriented_shared_edges=int(np.sum(orientation[incidence == 2] != 0)))
    # Polygon area vectors avoid imposing an invalid upward-normal rule on the
    # vertical walls. Translation to the first vertex keeps cross products local.
    p0 = coords[loops[starts]][face_index].astype(np.float64)
    crosses = np.cross(coords[a].astype(np.float64) - p0,
                       coords[b].astype(np.float64) - p0)
    area_vectors = np.add.reduceat(crosses, starts) * 0.5
    areas = np.linalg.norm(area_vectors, axis=1)
    check(report, "topology.no_degenerate_faces", np.all(areas > 1e-7),
          degenerate_faces=int(np.sum(areas <= 1e-7)), minimum_polygon_area_m2=float(areas.min()))
    normals_z = area_vectors[:, 2] / np.maximum(areas, 1e-20)
    check(report, "topology.surface_and_collar_winding", np.all(normals_z >= -1e-5),
          downward_faces=int(np.sum(normals_z < -1e-5)),
          vertical_wall_faces=int(np.sum(np.abs(normals_z) < 1e-5)))
    boundary = unique[incidence == 1]
    ba, bb = boundary // vertex_count, boundary % vertex_count
    components, simple_loops = boundary_components(ba, bb)
    check(report, "topology.boundaries_form_closed_loops", simple_loops,
          boundary_loops=len(components), boundary_edges=len(boundary))
    inner, outer = [], []
    for component in components:
        points = coords[component]
        on_box = np.any(np.abs(np.abs(points[:, :2]) - size/2) <= TOL, axis=1)
        (outer if np.all(on_box) else inner).append(component)
    check(report, "topology.one_world_perimeter", len(outer) == 1,
          outer_boundary_loops=len(outer))
    check(report, "topology.sparse_intentional_transition_openings", 1 <= len(inner) <= 4,
          internal_boundary_loops=len(inner), accepted_range=[1, 4])
    inner_stats = []
    for i, component in enumerate(inner):
        points = coords[component]
        check(report, f"topology.opening_{i + 1}_continues_to_transition_depth",
              np.all(np.abs(points[:, 2] + transition_depth) <= 0.1),
              minimum_z_m=float(points[:, 2].min()), maximum_z_m=float(points[:, 2].max()),
              expected_bottom_z_m=float(-transition_depth))
        inner_stats.append(dict(vertices=len(component), centroid_m=points.mean(axis=0).tolist(),
                                extent_m=np.ptp(points, axis=0).tolist()))
    euler = vertex_count - len(unique) + len(totals)
    check(report, "topology.euler_matches_openings", euler == 1 - len(inner),
          euler_characteristic=int(euler), expected=1 - len(inner))
    projected = np.abs(area_vectors[:, 2])
    slopes = np.degrees(np.arccos(np.clip(normals_z, 0, 1)))
    snap["surface_weights"] = np.bincount(a, weights=projected[face_index] / totals[face_index],
                                          minlength=vertex_count)
    report["topology"] = dict(boundary_edges=len(boundary), boundary_loops=len(components),
                              intentional_openings=inner_stats, euler_characteristic=int(euler),
                              horizontal_covered_area_km2=float(projected.sum()/1e6),
                              slope_degrees_percentiles=np.percentile(slopes, [50, 90, 95, 99, 100]).tolist(),
                              face_fraction_above_30_degrees=float(np.mean(slopes > 30)))
    # Return only surface edges for smoothness (vertical collar edges have zero XY length).
    return unique


def attribute_check(report, snap, edges):
    attrs, coords = snap["attributes"], snap["coords"]
    report["attribute_statistics"] = {}
    valid = {}
    weights = snap.get("surface_weights", np.ones(len(coords)))
    weight_sum = float(weights.sum())
    for name in ATTRIBUTES:
        attr = attrs.get(name)
        ok = (attr is not None and attr.get("domain") == "POINT"
              and attr.get("data_type") == "FLOAT" and "values" in attr
              and len(attr["values"]) == len(coords) and np.isfinite(attr["values"]).all())
        check(report, f"attributes.{name}_finite_point_float", ok)
        if ok:
            valid[name] = attr["values"]
            values = valid[name]
            report["attribute_statistics"][name] = dict(minimum=float(values.min()),
                maximum=float(values.max()), mean=float(np.mean(values)),
                percentiles=np.percentile(values, [5, 50, 95, 99]).tolist(), sha256=attr["sha256"])
            if name != "depth_m":
                check(report, f"attributes.{name}_has_spatial_variation", float(np.ptp(values)) > 1e-6,
                      value_range=float(np.ptp(values)))
    if "depth_m" in valid:
        error = float(np.max(np.abs(valid["depth_m"] + coords[:, 2])))
        check(report, "attributes.depth_m_matches_evaluated_geometry", error <= .1,
              maximum_error_m=error)
    if "TRANSITION_CANDIDATE" in valid:
        candidate = valid["TRANSITION_CANDIDATE"]
        check(report, "transition.candidate_is_normalized_0_1",
              candidate.min() >= -1e-5 and candidate.max() <= 1.00001,
              minimum=float(candidate.min()), maximum=float(candidate.max()))
        high = candidate > .65
        fraction = float(weights[high].sum() / weight_sum)
        check(report, "transition.high_suitability_is_present_and_sparse", .00001 < fraction < .08,
              threshold=.65, projected_area_fraction=fraction,
              projected_area_km2=float(weights[high].sum()/1e6))
        check(report, "transition.majority_is_unsuitable",
              float(weights[candidate < .1].sum()/weight_sum) > .70,
              projected_area_fraction_below_0_1=float(weights[candidate < .1].sum()/weight_sum))
    if "sediment_plain" in valid:
        quiet = valid["sediment_plain"] > .8
        fraction = float(weights[quiet].sum()/weight_sum)
        check(report, "sediment.negative_space_preserved", fraction > .05,
              threshold=.8, projected_area_fraction=fraction)
        a, b = edges // len(coords), edges % len(coords)
        delta = coords[b].astype(np.float64) - coords[a].astype(np.float64)
        horizontal = np.linalg.norm(delta[:, :2], axis=1)
        selected = quiet[a] & quiet[b] & (horizontal > 1e-4)
        check(report, "sediment.testable_horizontal_neighbors", np.sum(selected) > 100,
              edge_count=int(np.sum(selected)))
        if np.any(selected):
            gradients = np.abs(delta[selected, 2]) / horizontal[selected]
            p95 = float(np.percentile(gradients, 95))
            check(report, "sediment.quiet_region_has_low_gradient", p95 < .15,
                  slope_gradient_p95=p95, slope_degrees_p95=float(np.degrees(np.arctan(p95))))


def regular_height_samples(snap, size, resolution):
    """Rasterize matching XY lattice vertices; preserve holes as NaN.

    Where collars add another vertex at the same XY, select the upper terrain
    lip. This helper does not assume evaluated vertex order or topology counts.
    """
    coords = snap["coords"]
    spacing = size / (resolution - 1)
    lattice = (coords[:, :2].astype(np.float64) + size/2) / spacing
    ij = np.rint(lattice).astype(np.int64)
    good = (np.max(np.abs(lattice - ij), axis=1) < 1e-4) & np.all((ij >= 0) & (ij < resolution), axis=1)
    ids = ij[good, 1] * resolution + ij[good, 0]
    z = np.full(resolution * resolution, -np.inf, np.float32)
    np.maximum.at(z, ids, coords[good, 2])
    z[~np.isfinite(z)] = np.nan
    return z.reshape(resolution, resolution)


def relief_stats(z, spacing):
    dy, dx = np.gradient(z.astype(np.float64), spacing, spacing)
    slopes = np.degrees(np.arctan(np.sqrt(dx**2 + dy**2)))
    finite = np.isfinite(z) & np.isfinite(slopes)
    # A ~1 km baseline reveals macro changes independently of tiny noise.
    offset = max(1, round(1000 / spacing))
    baselines = np.concatenate((np.abs(z[:, offset:] - z[:, :-offset]).ravel(),
                                np.abs(z[offset:, :] - z[:-offset, :]).ravel()))
    baselines = baselines[np.isfinite(baselines)]
    # A 500 m central difference measures macro/meso walls without rewarding
    # vertex-scale jitter. Raw mesh slope above is retained as diagnostic data.
    halfspan = max(1, round(250 / spacing))
    dx_macro = (z[halfspan:-halfspan, 2*halfspan:] - z[halfspan:-halfspan, :-2*halfspan]) / (2*halfspan*spacing)
    dy_macro = (z[2*halfspan:, halfspan:-halfspan] - z[:-2*halfspan, halfspan:-halfspan]) / (2*halfspan*spacing)
    macro_slopes = np.degrees(np.arctan(np.sqrt(dx_macro**2 + dy_macro**2)))
    macro_slopes = macro_slopes[np.isfinite(macro_slopes)]
    return dict(valid_sample_count=int(np.sum(finite)),
                height_p95_p05_m=float(np.nanpercentile(z, 95) - np.nanpercentile(z, 5)),
                slope_p95_degrees=float(np.percentile(slopes[finite], 95)),
                slope_p99_degrees=float(np.percentile(slopes[finite], 99)),
                slope_fraction_above_15_degrees=float(np.mean(slopes[finite] > 15)),
                slope_500m_baseline_p95_degrees=float(np.percentile(macro_slopes, 95)),
                one_km_height_difference_p90_m=float(np.percentile(baselines, 90)),
                one_km_height_difference_p99_m=float(np.percentile(baselines, 99)))


def compare_previous(report, snap, previous_path, size, resolution):
    with np.load(previous_path) as previous:
        z_old, x_old = previous["z"], previous["x"]
        z_new = regular_height_samples(snap, size, resolution)
        if z_old.shape != z_new.shape or not np.isclose(float(x_old[-1] - x_old[0]), size):
            # Select old samples at the delivered resolution using its known grid.
            indices = np.rint(np.linspace(0, len(x_old)-1, resolution)).astype(int)
            z_old = z_old[np.ix_(indices, indices)]
        spacing = size / (resolution - 1)
        old, new = relief_stats(z_old, spacing), relief_stats(z_new, spacing)
        common = np.isfinite(z_old) & np.isfinite(z_new)
        rms = float(np.sqrt(np.mean((z_new[common].astype(np.float64) - z_old[common])**2)))
        report["comparison_to_v01"] = dict(source=str(previous_path), previous=old, revised=new,
                                           common_height_samples=int(np.sum(common)), rms_height_change_m=rms)
        check(report, "revision.evaluated_terrain_changed", rms > 1.0, rms_height_change_m=rms)
        check(report, "revision.steeper_major_landforms",
              new["slope_500m_baseline_p95_degrees"] > old["slope_500m_baseline_p95_degrees"] + .01,
              measurement_baseline_m=500,
              previous_slope_p95_degrees=old["slope_500m_baseline_p95_degrees"],
              revised_slope_p95_degrees=new["slope_500m_baseline_p95_degrees"])
        check(report, "revision.kilometre_scale_relief_increased",
              new["one_km_height_difference_p90_m"] > old["one_km_height_difference_p90_m"] + .1,
              previous_one_km_height_difference_p90_m=old["one_km_height_difference_p90_m"],
              revised_one_km_height_difference_p90_m=new["one_km_height_difference_p90_m"])


def main():
    args = args_from_cli()
    start = time.perf_counter()
    report = dict(schema_version=2, created_utc=datetime.now(timezone.utc).isoformat(),
                  blender_version=bpy.app.version_string, loaded_blend=bpy.data.filepath,
                  checks=[], failures=[], parameter_tests=[], seed_tests=[],
                  notes=["Validation evaluates live Geometry Nodes, including experimental inputs.",
                         "Only the outer perimeter and open-bottom transition loops may be boundary edges.",
                         "The first 50 m is reserved; terrain and collars must stay at depth <=350 m.",
                         "Percentile comparisons quantify the change; artistic quality requires visual inspection.",
                         "The validator never saves a blend file and restores all modified inputs."])
    obj = mod = None
    sockets, original = {}, {}
    initial_hash = None
    try:
        check(report, "file.loaded_from_disk", bool(bpy.data.filepath))
        if args.expected_blend:
            check(report, "file.expected_final_blend_is_open",
                  os.path.normcase(os.path.abspath(bpy.data.filepath)) ==
                  os.path.normcase(os.path.abspath(args.expected_blend)),
                  expected=str(args.expected_blend), observed=bpy.data.filepath)
        units = bpy.context.scene.unit_settings
        check(report, "units.metric_metres", units.system == "METRIC" and abs(units.scale_length-1) < 1e-8)
        objects = list(bpy.context.scene.objects)
        geometry = [item for item in objects if item.type not in {"CAMERA", "LIGHT", "EMPTY"}]
        report["scene_inventory"] = [dict(name=item.name, type=item.type) for item in objects]
        check(report, "scene.only_macro_terrain_geometry",
              len(geometry) == 1 and geometry[0].name == OBJECT_NAME and geometry[0].type == "MESH",
              geometry_objects=[item.name for item in geometry])
        obj = bpy.context.scene.objects[OBJECT_NAME]
        mod = obj.modifiers[MODIFIER_NAME]
        group = mod.node_group
        check(report, "generator.preserved_object_modifier_and_group",
              obj.name == OBJECT_NAME and mod.type == "NODES" and group.name == GROUP_NAME)
        check(report, "generator.enabled", mod.show_viewport and mod.show_render)
        sockets = {s.name: s for s in group.interface.items_tree
                   if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.socket_type != "NodeSocketGeometry"}
        seed_name = "WORLD_SEED" if "WORLD_SEED" in sockets else "World Seed"
        required = [seed_name, "Resolution", *REQUIRED_INPUTS]
        check(report, "generator.required_live_controls", all(name in sockets for name in required),
              observed=list(sockets), required=required)
        missing = [name for name in required if name not in sockets]
        if missing:
            raise RuntimeError("Missing input controls: " + ", ".join(missing))
        original = {name: get_value(mod, socket) for name, socket in sockets.items()}
        report["original_inputs"] = original.copy()
        size, resolution = float(original["World Size"]), int(original["Resolution"])
        check(report, "generator.default_world_is_10km", abs(size - 10000) < TOL, world_size_m=size)
        check(report, "generator.seed_and_resolution_are_integers",
              sockets[seed_name].socket_type == "NodeSocketInt" and sockets["Resolution"].socket_type == "NodeSocketInt")
        group_nodes = [node.node_tree.name for node in group.nodes
                       if node.bl_idname == "GeometryNodeGroup" and node.node_tree]
        report["modular_groups"] = group_nodes
        check(report, "generator.modular_geometry_nodes", len(set(group_nodes)) >= 7,
              module_count=len(set(group_nodes)))
        initial = snapshot(obj, topology=True)
        initial_hash = initial["coordinates_sha256"]
        report["original_mesh"] = bounds_check(report, initial, "default", size)
        edge_keys = topology_check(report, initial, size, float(original["Transition Depth"]))
        attribute_check(report, initial, edge_keys)
        compare_previous(report, initial, args.previous_survey, size, resolution)
        del initial, edge_keys
        set_value(mod, sockets["Resolution"], args.test_resolution)
        update(obj)
        baseline = snapshot(obj)
        bounds_check(report, baseline, "low_resolution", size)
        z_baseline = regular_height_samples(baseline, size, args.test_resolution)
        for seed in (7, 12345, int(original[seed_name]) + 1):
            set_value(mod, sockets[seed_name], seed)
            update(obj)
            changed = snapshot(obj)
            entry = bounds_check(report, changed, f"seed_{seed}", size)
            z_changed = regular_height_samples(changed, size, args.test_resolution)
            common = np.isfinite(z_baseline) & np.isfinite(z_changed)
            rms = float(np.sqrt(np.mean((z_changed[common].astype(np.float64)-z_baseline[common])**2)))
            entry.update(seed=seed, common_samples=int(np.sum(common)), rms_height_change_m=rms)
            report["seed_tests"].append(entry)
            check(report, f"seed_{seed}.changes_macro_geometry", rms > 1,
                  rms_height_change_m=rms, common_samples=int(np.sum(common)))
        set_value(mod, sockets[seed_name], original[seed_name])
        update(obj)
        repeated = snapshot(obj)
        check(report, "seed.deterministic_geometry_and_candidate_repeat",
              baseline["coordinates_sha256"] == repeated["coordinates_sha256"] and
              baseline["attributes"]["TRANSITION_CANDIDATE"]["sha256"] ==
              repeated["attributes"]["TRANSITION_CANDIDATE"]["sha256"])
        del repeated
        for name in REQUIRED_INPUTS:
            value = original[name]
            if name == "World Size":
                target = 8000.0
            elif name == "Transition Depth":
                target = max(300.0, float(value) - 4.0)
            elif "Density" in name:
                target = 0.0
            else:
                target = float(value) * .4 if abs(float(value)) > 1e-6 else .5
            set_value(mod, sockets[name], target)
            update(obj)
            changed = snapshot(obj)
            bounds_check(report, changed, "control_" + name.lower().replace(" ", "_"),
                         target if name == "World Size" else size)
            geometry_changes = changed["coordinates_sha256"] != baseline["coordinates_sha256"]
            ca, cb = changed["attributes"].get("TRANSITION_CANDIDATE"), baseline["attributes"].get("TRANSITION_CANDIDATE")
            candidate_changes = bool(ca and cb and ca.get("sha256") != cb.get("sha256"))
            entry = dict(control=name, original_value=value, tested_value=target,
                         changes_geometry=geometry_changes, changes_candidate=candidate_changes,
                         changed_vertices=changed["vertices"], baseline_vertices=baseline["vertices"])
            report["parameter_tests"].append(entry)
            check(report, "controls." + name.replace(" ", "_") + "_has_live_effect",
                  geometry_changes or candidate_changes, **entry)
            set_value(mod, sockets[name], value)
            update(obj)
        restored_low = snapshot(obj)
        check(report, "controls.all_parameter_experiments_restore_deterministically",
              restored_low["coordinates_sha256"] == baseline["coordinates_sha256"])
    except Exception:
        report["exception"] = traceback.format_exc()
        report["failures"].append("validator_exception")
    finally:
        if mod is not None and original:
            try:
                for name, value in original.items():
                    set_value(mod, sockets[name], value)
                update(obj)
                restored = snapshot(obj)
                check(report, "restore.original_inputs_and_geometry",
                      all(get_value(mod, sockets[name]) == value for name, value in original.items()) and
                      initial_hash == restored["coordinates_sha256"],
                      initial_sha256=initial_hash, restored_sha256=restored["coordinates_sha256"])
            except Exception:
                report["restore_exception"] = traceback.format_exc()
                report["failures"].append("restore_exception")
        report["passed"] = not report["failures"]
        report["duration_seconds"] = round(time.perf_counter() - start, 3)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("REVISION_VALIDATION " + json.dumps(dict(passed=report["passed"],
              checks=len(report["checks"]), failures=report["failures"],
              duration_seconds=report["duration_seconds"], output=str(args.output))), flush=True)
        if "exception" in report:
            print(report["exception"], flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
