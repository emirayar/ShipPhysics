"""Read-only Blender validation for the modular 10 km macro seabed.

Example:
  blender --background path/to/final.blend --python-exit-code 1 \
      --python work/macro-seafloor-v01/validate_macro.py -- \
      --expected-blend path/to/final.blend

The in-memory Geometry Nodes inputs are restored in a finally block. The .blend
is never saved by this script. Failures produce validation.json and exit nonzero.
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


OBJECT_NAME = "MACRO_SEAFLOOR"
MODIFIER_NAME = "WORLD_GENERATOR"
GROUP_NAME = "WORLD_GENERATOR"
EXTENT = 5000.0
MIN_Z = -350.0
MAX_Z = -50.0
TOLERANCE = 0.02


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().with_name("validation.json"))
    parser.add_argument("--expected-blend", type=Path)
    parser.add_argument("--seed-resolution", type=int, default=201)
    parser.add_argument("--min-seed-rms", type=float, default=1.0)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(args)


def require(report, name, passed, **details):
    report["checks"].append({"name": name, "passed": bool(passed), **details})
    if not passed:
        report["failures"].append(name)


def coordinate_hash(coords):
    # Canonical little-endian float32 in evaluated vertex order.
    return hashlib.sha256(np.asarray(coords, dtype="<f4").tobytes()).hexdigest()


def input_socket(group, name):
    matches = [item for item in group.interface.items_tree
               if item.item_type == "SOCKET" and item.in_out == "INPUT"
               and item.name == name]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one input socket {name!r}; found {len(matches)}")
    return matches[0]


def modifier_input_property(modifier, identifier):
    """Blender 5.2 uses typed modifier.properties.inputs instead of ID props."""
    properties = getattr(modifier, "properties", None)
    inputs = getattr(properties, "inputs", None) if properties is not None else None
    return getattr(inputs, identifier, None) if inputs is not None else None


def get_modifier_input(modifier, identifier, default=None):
    typed_property = modifier_input_property(modifier, identifier)
    if typed_property is not None:
        return typed_property.value
    return modifier.get(identifier, default)


def set_modifier_input(modifier, identifier, value):
    typed_property = modifier_input_property(modifier, identifier)
    if typed_property is not None:
        typed_property.value = value
    else:
        modifier[identifier] = value


def set_inputs(obj, modifier, seed_id, resolution_id, seed, resolution):
    set_modifier_input(modifier, seed_id, int(seed))
    set_modifier_input(modifier, resolution_id, int(resolution))
    obj.update_tag()
    bpy.context.view_layer.update()


def mesh_snapshot(obj, topology=False, attributes=()):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", coords.ravel())
        matrix = np.asarray(evaluated.matrix_world, dtype=np.float64)
        coords = (coords.astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]).astype(np.float32)
        result = {"coords": coords, "vertex_count": len(mesh.vertices),
                  "edge_count": len(mesh.edges), "face_count": len(mesh.polygons),
                  "hash": coordinate_hash(coords)}
        if attributes:
            result["attributes"] = {}
            for name in attributes:
                attr = mesh.attributes.get(name)
                if attr is None:
                    result["attributes"][name] = None
                    continue
                entry = {"domain": attr.domain, "data_type": attr.data_type}
                if attr.domain == "POINT" and attr.data_type == "FLOAT":
                    values = np.empty(len(attr.data), dtype=np.float32)
                    attr.data.foreach_get("value", values)
                    entry["values"] = values
                result["attributes"][name] = entry
        if topology:
            loop_totals = np.empty(len(mesh.polygons), dtype=np.int32)
            loop_starts = np.empty(len(mesh.polygons), dtype=np.int32)
            loop_vertices = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.polygons.foreach_get("loop_total", loop_totals)
            mesh.polygons.foreach_get("loop_start", loop_starts)
            mesh.loops.foreach_get("vertex_index", loop_vertices)
            result.update(loop_totals=loop_totals, loop_starts=loop_starts,
                          loop_vertices=loop_vertices)
        return result
    finally:
        evaluated.to_mesh_clear()


def inspect_coordinates(report, snapshot, label):
    coords = snapshot["coords"]
    finite = bool(np.isfinite(coords).all())
    require(report, f"{label}.nonempty_finite_coordinates", len(coords) > 0 and finite,
            vertex_count=len(coords))
    if not len(coords) or not finite:
        return
    minimum = coords.min(axis=0).astype(float)
    maximum = coords.max(axis=0).astype(float)
    require(report, f"{label}.exact_10km_xy_bounds",
            np.allclose(minimum[:2], [-EXTENT, -EXTENT], atol=TOLERANCE, rtol=0)
            and np.allclose(maximum[:2], [EXTENT, EXTENT], atol=TOLERANCE, rtol=0),
            minimum_m=minimum.tolist(), maximum_m=maximum.tolist())
    require(report, f"{label}.50m_navigation_clearance",
            maximum[2] <= MAX_Z + TOLERANCE,
            shallowest_z_m=float(maximum[2]), minimum_clearance_m=float(-maximum[2]))
    require(report, f"{label}.350m_depth_limit", minimum[2] >= MIN_Z - TOLERANCE,
            deepest_z_m=float(minimum[2]))
    snapshot["summary"] = {
        "vertex_count": snapshot["vertex_count"], "edge_count": snapshot["edge_count"],
        "face_count": snapshot["face_count"], "coordinates_sha256": snapshot["hash"],
        "minimum_xyz_m": minimum.tolist(), "maximum_xyz_m": maximum.tolist(),
        "dimensions_xyz_m": (maximum - minimum).tolist(),
        "height_percentiles_m": dict(zip(
            ["0", "5", "25", "50", "75", "95", "100"],
            np.percentile(coords[:, 2], [0, 5, 25, 50, 75, 95, 100]).astype(float).tolist())),
    }


def inspect_topology(report, snapshot, resolution):
    coords = snapshot["coords"]
    totals = snapshot["loop_totals"]
    vertex_count = len(coords)
    face_count = snapshot["face_count"]
    all_quads = bool(len(totals) and np.all(totals == 4))
    require(report, "topology.regular_quad_grid_counts",
            vertex_count == resolution ** 2
            and face_count == (resolution - 1) ** 2 and all_quads,
            resolution=resolution, vertex_count=vertex_count, face_count=face_count,
            nonquad_faces=int(np.count_nonzero(totals != 4)))
    if not all_quads or not vertex_count:
        return
    starts = snapshot["loop_starts"]
    faces = snapshot["loop_vertices"][starts[:, None] + np.arange(4)]
    p0 = coords[faces[:, 0]].astype(np.float64)
    d1 = coords[faces[:, 1]].astype(np.float64) - p0
    d2 = coords[faces[:, 2]].astype(np.float64) - p0
    d3 = coords[faces[:, 3]].astype(np.float64) - p0
    cross1 = np.cross(d1, d2)
    cross2 = np.cross(d2, d3)
    triangle_area1 = np.linalg.norm(cross1, axis=1) * 0.5
    triangle_area2 = np.linalg.norm(cross2, axis=1) * 0.5
    degenerate = (triangle_area1 <= 1e-8) | (triangle_area2 <= 1e-8)
    wrong_winding = (cross1[:, 2] <= 1e-8) | (cross2[:, 2] <= 1e-8)
    require(report, "topology.no_degenerate_faces", not np.any(degenerate),
            degenerate_faces=int(np.count_nonzero(degenerate)),
            minimum_triangle_area_m2=float(min(triangle_area1.min(), triangle_area2.min())))
    require(report, "topology.upward_face_winding", not np.any(wrong_winding),
            downward_or_vertical_faces=int(np.count_nonzero(wrong_winding)))
    normal_sum = cross1 + cross2
    cos_slope = normal_sum[:, 2] / np.maximum(np.linalg.norm(normal_sum, axis=1), 1e-20)
    slopes = np.degrees(np.arccos(np.clip(cos_slope, -1, 1)))
    report["topology"] = {
        "slope_degrees_percentiles": dict(zip(
            ["50", "90", "99", "100"], np.percentile(slopes, [50, 90, 99, 100]).tolist())),
        "face_fraction_below_5_degree_slope": float(np.mean(slopes < 5.0)),
        "face_fraction_above_30_degree_slope": float(np.mean(slopes > 30.0)),
    }
    del p0, d1, d2, d3, cross1, cross2, normal_sum, triangle_area1, triangle_area2

    # Count incidence from face loops, independently of Blender's edge flags.
    a = faces.ravel().astype(np.int64)
    b = np.roll(faces, -1, axis=1).ravel().astype(np.int64)
    keys = np.minimum(a, b) * vertex_count + np.maximum(a, b)
    unique_keys, incidence = np.unique(keys, return_counts=True)
    boundary = unique_keys[incidence == 1]
    boundary_a = coords[boundary // vertex_count]
    boundary_b = coords[boundary % vertex_count]
    on_box = np.zeros(len(boundary), dtype=bool)
    for axis in (0, 1):
        for side in (-EXTENT, EXTENT):
            on_box |= (np.abs(boundary_a[:, axis] - side) <= TOLERANCE) & (
                np.abs(boundary_b[:, axis] - side) <= TOLERANCE)
    incidence_bad = (incidence < 1) | (incidence > 2)
    used_vertices = np.unique(faces)
    require(report, "topology.manifold_surface_interior", not np.any(incidence_bad),
            edges_with_more_than_two_faces=int(np.count_nonzero(incidence > 2)))
    require(report, "topology.boundary_only_on_world_perimeter",
            bool(len(boundary)) and bool(np.all(on_box)),
            boundary_edge_count=len(boundary), internal_boundary_edges=int(np.count_nonzero(~on_box)))
    require(report, "topology.expected_outer_boundary_count",
            len(boundary) == 4 * (resolution - 1),
            observed=len(boundary), expected=4 * (resolution - 1))
    require(report, "topology.no_loose_vertices_or_edges",
            len(used_vertices) == vertex_count and len(unique_keys) == snapshot["edge_count"],
            unused_vertices=vertex_count - len(used_vertices),
            mesh_edge_count=snapshot["edge_count"], face_edge_count=len(unique_keys))
    euler = vertex_count - len(unique_keys) + face_count
    require(report, "topology.disk_euler_characteristic", euler == 1, euler_characteristic=euler)
    report["topology"].update(boundary_edge_count=len(boundary), unique_edge_count=len(unique_keys),
                              euler_characteristic=euler)
    inspect_sediment_smoothness(report, snapshot, unique_keys)


def inspect_sediment_smoothness(report, snapshot, edge_keys):
    """Quiet sediment must remain spatially smooth at the actual mesh spacing."""
    coords = snapshot["coords"]
    attr = snapshot.get("attributes", {}).get("sediment_plain")
    valid_attribute = (attr is not None and attr.get("domain") == "POINT"
                       and attr.get("data_type") == "FLOAT" and "values" in attr
                       and len(attr["values"]) == len(coords)
                       and np.isfinite(attr["values"]).all())
    require(report, "spatial.sediment_plain_attribute_available", valid_attribute)
    if not valid_attribute:
        return
    quiet = attr["values"] > 0.95
    a = edge_keys // len(coords)
    b = edge_keys % len(coords)
    selected = quiet[a] & quiet[b]
    selected_count = int(np.count_nonzero(selected))
    require(report, "spatial.sediment_region_has_testable_neighbors", selected_count >= 100,
            selected_edge_count=selected_count, sediment_vertex_fraction=float(np.mean(quiet)))
    if selected_count == 0:
        return
    delta = coords[b[selected]].astype(np.float64) - coords[a[selected]].astype(np.float64)
    distances = np.linalg.norm(delta[:, :2], axis=1)
    nonzero = distances > 1e-6
    require(report, "spatial.sediment_edges_have_nonzero_horizontal_length", np.all(nonzero))
    if not np.all(nonzero):
        return
    equivalent_step = np.abs(delta[:, 2]) / distances * 12.5
    max_step = float(equivalent_step.max())
    report["sediment_smoothness"] = {
        "attribute_threshold": 0.95, "selected_edge_count": selected_count,
        "sediment_vertex_fraction": float(np.mean(quiet)),
        "horizontal_edge_length_range_m": [float(distances.min()), float(distances.max())],
        "height_change_per_12_5m_percentiles_m": dict(zip(
            ["50", "95", "99", "100"], np.percentile(equivalent_step, [50, 95, 99, 100]).tolist())),
        "maximum_allowed_height_change_per_12_5m_m": 3.0,
    }
    require(report, "spatial.sediment_neighbors_are_smooth", max_step <= 3.0,
            maximum_height_change_per_12_5m_m=max_step, maximum_allowed_m=3.0)


def inspect_resolution_independence(report, coarse, fine, coarse_resolution, fine_resolution):
    """The geological field at a fixed world XY must not depend on vertex index."""
    coarse_coords, fine_coords = coarse["coords"], fine["coords"]
    require(report, "spatial.comparison_resolutions_have_expected_vertex_counts",
            len(coarse_coords) == coarse_resolution ** 2 and len(fine_coords) == fine_resolution ** 2,
            coarse_resolution=coarse_resolution, fine_resolution=fine_resolution,
            coarse_vertex_count=len(coarse_coords), fine_vertex_count=len(fine_coords))
    spacing = (EXTENT * 2.0) / (coarse_resolution - 1)
    lattice_xy = (fine_coords[:, :2].astype(np.float64) + EXTENT) / spacing
    shared = np.all(np.abs(lattice_xy - np.rint(lattice_xy)) <= 1e-5, axis=1)
    fine_shared = fine_coords[shared]
    require(report, "spatial.both_resolutions_share_all_coarse_xy_samples",
            len(fine_shared) == len(coarse_coords),
            shared_sample_count=len(fine_shared), expected_sample_count=len(coarse_coords))
    if not len(coarse_coords) or len(fine_shared) != len(coarse_coords):
        return
    coarse_sorted = coarse_coords[np.lexsort((coarse_coords[:, 1], coarse_coords[:, 0]))]
    fine_sorted = fine_shared[np.lexsort((fine_shared[:, 1], fine_shared[:, 0]))]
    xy_difference = np.abs(coarse_sorted[:, :2] - fine_sorted[:, :2])
    xy_max = float(xy_difference.max())
    require(report, "spatial.resolution_comparison_uses_matching_world_xy", xy_max <= TOLERANCE,
            maximum_xy_difference_m=xy_max)
    if xy_max > TOLERANCE:
        return
    dz = fine_sorted[:, 2].astype(np.float64) - coarse_sorted[:, 2].astype(np.float64)
    max_dz = float(np.abs(dz).max())
    rms = float(np.sqrt(np.mean(dz ** 2)))
    report["resolution_independence"] = {
        "coarse_resolution": coarse_resolution, "fine_resolution": fine_resolution,
        "same_world_xy_samples": len(coarse_coords), "maximum_xy_difference_m": xy_max,
        "maximum_height_difference_m": max_dz, "rms_height_difference_m": rms,
        "maximum_allowed_height_difference_m": 0.02,
    }
    require(report, "spatial.same_world_xy_has_resolution_independent_height", max_dz <= 0.02,
            maximum_height_difference_m=max_dz, rms_height_difference_m=rms, maximum_allowed_m=0.02)


def main():
    args = parse_args()
    start = time.perf_counter()
    report = {"schema_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
              "blender_version": bpy.app.version_string, "loaded_blend": bpy.data.filepath,
              "checks": [], "failures": [], "seed_tests": [],
              "notes": ["Z=0 is sea level; terrain is confined to -350 <= Z <= -50 metres.",
                        "This is intentionally an open heightfield; its only open edges must be on the square perimeter.",
                        "Cameras, lights and empty controls are allowed; only one terrain geometry object is allowed.",
                        "Numeric validation does not by itself certify visual geological quality.",
                        "No .blend file is saved or overwritten by this validator."]}
    obj = modifier = None
    original_seed = original_resolution = None
    seed_id = resolution_id = None
    initial_hash = None
    try:
        require(report, "file.loaded_from_disk", bool(bpy.data.filepath))
        if args.expected_blend:
            observed = os.path.normcase(os.path.abspath(bpy.data.filepath))
            expected = os.path.normcase(os.path.abspath(args.expected_blend))
            require(report, "file.expected_final_blend_is_open", observed == expected,
                    expected=str(args.expected_blend.resolve()), observed=bpy.data.filepath)
        units = bpy.context.scene.unit_settings
        require(report, "units.metric_metres", units.system == "METRIC"
                and abs(units.scale_length - 1.0) < 1e-8,
                system=units.system, scale_length=float(units.scale_length), length_unit=units.length_unit)
        objects = list(bpy.context.scene.objects)
        geometry_objects = [item for item in objects if item.type not in {"CAMERA", "LIGHT", "EMPTY"}]
        report["scene_inventory"] = [{"name": item.name, "type": item.type} for item in objects]
        require(report, "scene.exactly_one_terrain_geometry_object",
                len(geometry_objects) == 1 and geometry_objects[0].name == OBJECT_NAME
                and geometry_objects[0].type == "MESH",
                geometry_objects=[{"name": item.name, "type": item.type} for item in geometry_objects])
        obj = bpy.context.scene.objects.get(OBJECT_NAME)
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Required terrain mesh {OBJECT_NAME!r} is absent")
        modifier = obj.modifiers.get(MODIFIER_NAME)
        if modifier is None or modifier.type != "NODES" or modifier.node_group is None:
            raise RuntimeError(f"Required Geometry Nodes modifier {MODIFIER_NAME!r} is absent")
        group = modifier.node_group
        require(report, "generator.group_name", group.name == GROUP_NAME, observed=group.name)
        require(report, "generator.enabled_in_viewport_and_render", modifier.show_viewport and modifier.show_render)
        seed_socket = input_socket(group, "WORLD_SEED")
        resolution_socket = input_socket(group, "Resolution")
        require(report, "generator.seed_and_resolution_are_integer_inputs",
                seed_socket.socket_type == "NodeSocketInt" and resolution_socket.socket_type == "NodeSocketInt",
                seed_type=seed_socket.socket_type, resolution_type=resolution_socket.socket_type)
        seed_id, resolution_id = seed_socket.identifier, resolution_socket.identifier
        original_seed = int(get_modifier_input(modifier, seed_id, seed_socket.default_value))
        original_resolution = int(get_modifier_input(modifier, resolution_id, resolution_socket.default_value))
        report["generator"] = {"object": obj.name, "modifier": modifier.name, "node_group": group.name,
                               "original_seed": original_seed, "original_resolution": original_resolution,
                               "seed_test_resolution": args.seed_resolution}
        initial = mesh_snapshot(obj, topology=True, attributes=("sediment_plain",))
        initial_hash = initial["hash"]
        inspect_coordinates(report, initial, "original")
        inspect_topology(report, initial, original_resolution)
        report["original_mesh"] = initial.get("summary", {})
        del initial

        set_inputs(obj, modifier, seed_id, resolution_id, original_seed, args.seed_resolution)
        baseline = mesh_snapshot(obj)
        inspect_coordinates(report, baseline, "seed_baseline")
        report["seed_baseline"] = baseline.get("summary", {})
        fine_resolution = (args.seed_resolution - 1) * 2 + 1
        set_inputs(obj, modifier, seed_id, resolution_id, original_seed, fine_resolution)
        fine = mesh_snapshot(obj)
        inspect_coordinates(report, fine, "resolution_comparison")
        inspect_resolution_independence(report, baseline, fine, args.seed_resolution, fine_resolution)
        del fine
        for seed in (7, 12345, 849232):
            set_inputs(obj, modifier, seed_id, resolution_id, seed, args.seed_resolution)
            snapshot = mesh_snapshot(obj)
            inspect_coordinates(report, snapshot, f"seed_{seed}")
            matching_shape = snapshot["coords"].shape == baseline["coords"].shape
            require(report, f"seed_{seed}.stable_mesh_shape", matching_shape,
                    observed=list(snapshot["coords"].shape), expected=list(baseline["coords"].shape))
            entry = {"seed": seed, **snapshot.get("summary", {})}
            if matching_shape:
                delta = snapshot["coords"][:, 2].astype(np.float64) - baseline["coords"][:, 2]
                rms = float(np.sqrt(np.mean(delta ** 2)))
                entry.update(rms_height_difference_from_original_seed_m=rms,
                             maximum_height_difference_m=float(np.max(np.abs(delta))))
                if seed != original_seed:
                    require(report, f"seed_{seed}.changes_macro_terrain",
                            snapshot["hash"] != baseline["hash"] and rms >= args.min_seed_rms,
                            rms_height_change_m=rms, required_minimum_rms_m=args.min_seed_rms)
            report["seed_tests"].append(entry)
            del snapshot

        set_inputs(obj, modifier, seed_id, resolution_id, original_seed, args.seed_resolution)
        repeat = mesh_snapshot(obj)
        require(report, "seed.deterministic_repeat", repeat["hash"] == baseline["hash"],
                baseline_sha256=baseline["hash"], repeated_sha256=repeat["hash"])
        report["seed_repeat_sha256"] = repeat["hash"]
        distinct_seed_hashes = {original_seed: baseline["hash"]}
        distinct_seed_hashes.update({entry["seed"]: entry["coordinates_sha256"] for entry in report["seed_tests"]
                                    if "coordinates_sha256" in entry})
        require(report, "seed.distinct_seeds_have_distinct_geometry",
                len(set(distinct_seed_hashes.values())) == len(distinct_seed_hashes),
                seeds=list(distinct_seed_hashes), unique_hashes=len(set(distinct_seed_hashes.values())))
    except Exception:
        report["exception"] = traceback.format_exc()
        report["failures"].append("validator_exception")
    finally:
        if modifier is not None and original_seed is not None and original_resolution is not None:
            try:
                set_inputs(obj, modifier, seed_id, resolution_id, original_seed, original_resolution)
                restored = mesh_snapshot(obj)
                report["restored_mesh_sha256"] = restored["hash"]
                require(report, "restore.original_inputs_and_geometry",
                        int(get_modifier_input(modifier, seed_id)) == original_seed
                        and int(get_modifier_input(modifier, resolution_id)) == original_resolution
                        and initial_hash is not None and restored["hash"] == initial_hash,
                        seed=int(get_modifier_input(modifier, seed_id)),
                        resolution=int(get_modifier_input(modifier, resolution_id)),
                        original_sha256=initial_hash, restored_sha256=restored["hash"])
            except Exception:
                report["restore_exception"] = traceback.format_exc()
                report["failures"].append("restore_exception")
        report["duration_seconds"] = round(time.perf_counter() - start, 3)
        report["passed"] = not report["failures"]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("MACRO_VALIDATION " + json.dumps({"passed": report["passed"], "output": str(args.output.resolve()),
                                               "checks": len(report["checks"]), "failures": report["failures"],
                                               "duration_seconds": report["duration_seconds"]}))
        if "exception" in report:
            print(report["exception"])
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
