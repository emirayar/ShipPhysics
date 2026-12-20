"""Read-only V03 geology validation against the actual saved V02 mesh.

Run in a background Blender process with V03 loaded. This script opens the real
V02 file for comparison, reopens V03, exercises controls in memory, then reopens
V03 again. It NEVER saves a .blend. Statistics use projected polygon area, so
vertical opening walls do not inflate the geological density percentages.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / "macro-seafloor-v02"
OBJECT = "MACRO_SEAFLOOR"
MODIFIER = "WORLD_GENERATOR"
OLD_ATTRIBUTES = (
    "TRANSITION_CANDIDATE", "depth_m", "slope", "curvature", "canyon_depth",
    "fault_density", "geological_activity", "rock_exposure", "local_depression",
    "sediment_plain", "transition_mouth", "portal_province",
)
NEW_ATTRIBUTES = (
    "primary_protection", "secondary_delta_m", "GEOLOGY_ZONE",
    "secondary_density", "secondary_source_z_m",
)
NEW_INPUTS = ("Secondary Strength", "Sediment Variation", "Secondary Density")


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected-blend", type=Path,
                   default=ROOT / "Odysseyus_Macro_Seafloor_v03.blend")
    p.add_argument("--previous-blend", type=Path,
                   default=PREVIOUS / "Odysseyus_Macro_Seafloor_v02.blend")
    p.add_argument("--output", type=Path, default=ROOT / "validation_v03.json")
    p.add_argument("--test-resolution", type=int, default=201)
    tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(tail)


def check(r, name, result, **details):
    r["checks"].append(dict(name=name, passed=bool(result), **details))
    if not result:
        r["failures"].append(name)


def digest(a):
    a = np.ascontiguousarray(a)
    return hashlib.sha256(a.tobytes()).hexdigest()


def file_digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inputs(obj):
    mod = obj.modifiers[MODIFIER]
    sockets = {s.name: s for s in mod.node_group.interface.items_tree
               if s.item_type == "SOCKET" and s.in_out == "INPUT"
               and s.socket_type != "NodeSocketGeometry"}
    return mod, sockets


def get(mod, socket):
    props = getattr(mod, "properties", None)
    pin = getattr(props, "inputs", None) if props is not None else None
    value = getattr(pin, socket.identifier, None) if pin is not None else None
    return value.value if value is not None else mod.get(socket.identifier, socket.default_value)


def set_value(obj, name, value):
    mod, sockets = inputs(obj)
    props = getattr(mod, "properties", None)
    pin = getattr(props, "inputs", None) if props is not None else None
    typed = getattr(pin, sockets[name].identifier, None) if pin is not None else None
    if typed is not None:
        typed.value = value
    else:
        mod[sockets[name].identifier] = value
    obj.update_tag()
    bpy.context.view_layer.update()


def controls(obj):
    mod, sockets = inputs(obj)
    return {name: get(mod, socket) for name, socket in sockets.items()}


def snapshot(obj, topology=False):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", coords.ravel())
        matrix = np.asarray(evaluated.matrix_world, np.float64)
        coords = (coords @ matrix[:3, :3].T + matrix[:3, 3]).astype(np.float32)
        attrs = {}
        for name in OLD_ATTRIBUTES + NEW_ATTRIBUTES:
            attr = mesh.attributes.get(name)
            if attr is None:
                continue
            if attr.domain != "POINT" or attr.data_type not in ("FLOAT", "INT", "BOOLEAN"):
                attrs[name] = {"domain": attr.domain, "data_type": attr.data_type}
                continue
            dtype = np.float32 if attr.data_type == "FLOAT" else np.int32
            values = np.empty(len(attr.data), dtype)
            attr.data.foreach_get("value", values)
            attrs[name] = dict(values=values, domain=attr.domain, data_type=attr.data_type)
        out = dict(coords=coords, attributes=attrs, vertices=len(mesh.vertices),
                   edges=len(mesh.edges), faces=len(mesh.polygons),
                   coordinates_sha256=digest(coords), controls=controls(obj),
                   mesh_objects=sorted(o.name for o in bpy.context.scene.objects if o.type == "MESH"))
        if topology:
            for key, collection, prop in (("totals", mesh.polygons, "loop_total"),
                                           ("starts", mesh.polygons, "loop_start"),
                                           ("loops", mesh.loops, "vertex_index")):
                arr = np.empty(len(collection), np.int32)
                collection.foreach_get(prop, arr)
                out[key] = arr
        return out
    finally:
        evaluated.to_mesh_clear()


def values(snap, name):
    return snap["attributes"].get(name, {}).get("values")


def bounds(r, snap, label):
    v = snap["coords"]
    check(r, label + ".finite_mesh", len(v) > 0 and np.isfinite(v).all(), vertices=len(v))
    lo, hi = v.min(axis=0), v.max(axis=0)
    check(r, label + ".10km_xy_extent", np.allclose(lo[:2], [-5000, -5000], atol=.001, rtol=0)
          and np.allclose(hi[:2], [5000, 5000], atol=.001, rtol=0),
          minimum_xyz_m=lo.tolist(), maximum_xyz_m=hi.tolist())
    check(r, label + ".surface_50m_clear", hi[2] <= -50 + .001,
          shallowest_z_m=float(hi[2]))
    check(r, label + ".maximum_depth_350m", lo[2] >= -350 - .001,
          deepest_z_m=float(lo[2]))


def weighted_percentile(a, w, percentile):
    ok = np.isfinite(a) & (w > 0)
    a, w = a[ok], w[ok]
    if not len(a):
        return None
    order = np.argsort(a)
    return float(np.interp(percentile / 100 * w.sum(), np.cumsum(w[order]), a[order]))


def weighted_rms(a, w):
    if w.sum() <= 0:
        return None
    return float(np.sqrt(np.sum(a.astype(np.float64) ** 2 * w) / w.sum()))


def density_quality(r, current, previous):
    coords = current["coords"]
    delta = coords[:, 2].astype(np.float64) - previous["coords"][:, 2]
    w = current["surface_weights"]
    total = w.sum()
    protection = values(current, "primary_protection")
    zone = values(current, "GEOLOGY_ZONE")
    density = values(current, "secondary_density")
    reported_delta = values(current, "secondary_delta_m")
    source_z = values(current, "secondary_source_z_m")
    for name in NEW_ATTRIBUTES:
        a = values(current, name)
        check(r, "attributes." + name + "_present_finite", a is not None and len(a) == len(coords)
              and np.isfinite(a).all())
    if any(a is None for a in (protection, zone, density, reported_delta, source_z)):
        raise RuntimeError("Required V03 evaluated attributes are missing")
    check(r, "attributes.primary_protection_in_unit_interval",
          protection.min() >= -.0001 and protection.max() <= 1.0001)
    check(r, "attributes.secondary_density_in_unit_interval",
          density.min() >= -.0001 and density.max() <= 1.0001)
    check(r, "attributes.source_z_matches_actual_v02", np.array_equal(source_z, previous["coords"][:, 2]),
          max_difference_m=float(np.max(np.abs(source_z - previous["coords"][:, 2]))))
    check(r, "attributes.delta_matches_real_mesh_change", np.allclose(reported_delta, delta, atol=.001, rtol=0),
          max_difference_m=float(np.max(np.abs(reported_delta - delta))))
    valid_zones = np.isin(zone, [0, 1, 2, 3])
    check(r, "density.exhaustive_disjoint_four_classes", valid_zones.all(),
          invalid_vertices=int(np.sum(~valid_zones)))
    targets = {0: ("quiet_sediment", .20, .30), 1: ("secondary", .40, .50),
               2: ("strong_macro", .15, .25), 3: ("dramatic", .05, .10)}
    r["density_by_projected_area"] = {}
    for number, (name, low, high) in targets.items():
        mask = zone == number
        fraction = float(w[mask].sum() / total)
        entry = dict(fraction=fraction, area_km2=float(w[mask].sum() / 1e6),
                     target_fraction=[low, high], rms_displacement_m=weighted_rms(delta[mask], w[mask]),
                     absolute_displacement_p95_m=weighted_percentile(np.abs(delta[mask]), w[mask], 95))
        r["density_by_projected_area"][name] = entry
        check(r, "density." + name + "_target", low <= fraction <= high, **entry)
    protected = protection >= .99999
    protected_fraction = float(w[protected].sum() / total)
    check(r, "preservation.protection_has_meaningful_surface_coverage", protected_fraction > .10,
          protected_surface_fraction=protected_fraction)
    check(r, "preservation.fully_protected_vertices_unchanged",
          np.array_equal(coords[protected], previous["coords"][protected]),
          protected_vertices=int(protected.sum()),
          max_displacement_m=float(np.max(np.abs(delta[protected]))) if protected.any() else None)
    check(r, "detail.secondary_displacement_bounded", np.max(np.abs(delta)) <= 35.001,
          maximum_absolute_displacement_m=float(np.max(np.abs(delta))))
    quiet = zone == 0
    quiet_rms = weighted_rms(delta[quiet], w[quiet])
    quiet_p95 = weighted_percentile(np.abs(delta[quiet]), w[quiet], 95)
    check(r, "detail.quiet_surface_has_subtle_variation", quiet_rms is not None and quiet_rms > .05
          and quiet_p95 is not None and quiet_p95 < 8,
          rms_displacement_m=quiet_rms, absolute_displacement_p95_m=quiet_p95)
    outside = (np.max(np.abs(coords[:, :2]), axis=1) > 3500) & (protection < .95) & (w > 0)
    outside_weights = w[outside]
    changed_outside = float(np.sum(outside_weights[np.abs(delta[outside]) > .05]) / outside_weights.sum())
    check(r, "detail.outer_unprotected_areas_enriched", changed_outside > .5,
          changed_projected_area_fraction=changed_outside,
          outer_area_km2=float(outside_weights.sum() / 1e6),
          rms_displacement_m=weighted_rms(delta[outside], outside_weights))
    r["displacement"] = dict(minimum_m=float(delta.min()), maximum_m=float(delta.max()),
                             projected_rms_m=weighted_rms(delta, w),
                             changed_surface_fraction=float(w[np.abs(delta) > .05].sum() / total),
                             source_z_sha256=digest(previous["coords"][:, 2]),
                             final_z_sha256=digest(coords[:, 2]))
    r["depth_distribution_by_projected_area"] = {}
    for near, far in ((50, 100), (100, 180), (180, 260), (260, 350)):
        current_depth = -coords[:, 2]
        previous_depth = -previous["coords"][:, 2]
        final_band = (current_depth >= near) & (current_depth < far if far < 350 else current_depth <= far)
        original_band = (previous_depth >= near) & (previous_depth < far if far < 350 else previous_depth <= far)
        r["depth_distribution_by_projected_area"][f"{near}_to_{far}_m"] = dict(
            previous_fraction=float(w[original_band].sum() / total),
            final_fraction=float(w[final_band].sum() / total))
    # Independent geometry slopes describe final quiet areas, rather than treating
    # a classification label alone as evidence that sediment remains quiet.
    loops, starts, totals = (current[k] for k in ("loops", "starts", "totals"))
    next_loop = np.arange(len(loops)) + 1
    next_loop[starts + totals - 1] = starts
    face_index = np.repeat(np.arange(len(totals)), totals)
    origin = coords[loops[starts]][face_index].astype(np.float64)
    crosses = np.cross(coords[loops].astype(np.float64) - origin,
                       coords[loops[next_loop]].astype(np.float64) - origin)
    vectors = np.add.reduceat(crosses, starts) * .5
    projected = np.abs(vectors[:, 2])
    slope = np.degrees(np.arctan2(np.linalg.norm(vectors[:, :2], axis=1), projected))
    face_quiet = np.add.reduceat((zone[loops] == 0).astype(np.int32), starts) == totals
    q95 = weighted_percentile(slope[face_quiet], projected[face_quiet], 95)
    r["quiet_final_surface"] = dict(slope_p95_degrees=q95,
        exactly_horizontal_area_fraction=float(projected[face_quiet & (slope < .001)].sum()
                                              / max(projected[face_quiet].sum(), 1)))
    check(r, "detail.quiet_sediment_remains_gently_sloped", q95 is not None and q95 < 15,
          slope_p95_degrees=q95)


def actual_baseline_comparison(r, current, previous):
    for key in ("vertices", "edges", "faces"):
        check(r, "preservation." + key + "_unchanged", current[key] == previous[key],
              previous=previous[key], current=current[key])
    same_topology = all(np.array_equal(current[k], previous[k]) for k in ("totals", "starts", "loops"))
    check(r, "preservation.exact_polygon_topology_unchanged", same_topology)
    if current["coords"].shape != previous["coords"].shape:
        raise RuntimeError("Cannot compare paired geometry: vertex count differs")
    check(r, "preservation.all_xy_coordinates_exact", np.array_equal(current["coords"][:, :2], previous["coords"][:, :2]))
    check(r, "preservation.actual_depth_extrema_unchanged",
          np.allclose([current["coords"][:, 2].min(), current["coords"][:, 2].max()],
                      [previous["coords"][:, 2].min(), previous["coords"][:, 2].max()], atol=.001, rtol=0),
          previous_z_range_m=[float(previous["coords"][:, 2].min()), float(previous["coords"][:, 2].max())],
          current_z_range_m=[float(current["coords"][:, 2].min()), float(current["coords"][:, 2].max())])
    check(r, "preservation.no_new_mesh_assets", current["mesh_objects"] == previous["mesh_objects"],
          previous_mesh_objects=previous["mesh_objects"], current_mesh_objects=current["mesh_objects"])
    for name in OLD_ATTRIBUTES:
        old, new = values(previous, name), values(current, name)
        check(r, "preservation." + name + "_retained", old is not None and new is not None)
        if old is None or new is None:
            continue
        if name == "depth_m":
            # Either historical macro depth or updated final depth is acceptable
            # if recorded explicitly; the mesh envelope is tested independently.
            historical = np.array_equal(old, new)
            final = np.allclose(new, -current["coords"][:, 2], atol=.025, rtol=0)
            check(r, "attributes.depth_m_has_explicit_consistent_meaning", historical or final,
                  meaning="preserved_v02_macro_depth" if historical else "final_geometry_depth" if final else "inconsistent")
        else:
            check(r, "preservation." + name + "_exact_values", np.array_equal(old, new),
                  maximum_absolute_difference=float(np.max(np.abs(old.astype(float) - new))))
    mouth = values(previous, "transition_mouth")
    if mouth is not None:
        mouth_mask = mouth > .5
        check(r, "preservation.transition_mouth_geometry_exact",
              mouth_mask.any() and np.array_equal(current["coords"][mouth_mask], previous["coords"][mouth_mask]),
              paired_vertices=int(mouth_mask.sum()))
    for name, value in previous["controls"].items():
        check(r, "preservation.control_" + name.replace(" ", "_"), current["controls"].get(name) == value,
              previous=value, current=current["controls"].get(name))


def height_grid(snap, resolution):
    v = snap["coords"]
    ix = np.rint((v[:, 0] + 5000) / 10000 * (resolution - 1)).astype(np.int32)
    iy = np.rint((v[:, 1] + 5000) / 10000 * (resolution - 1)).astype(np.int32)
    z = np.full((resolution, resolution), -np.inf, np.float32)
    np.maximum.at(z, (iy, ix), v[:, 2])
    return z


def parameter_tests(r, args, final_path, original, low_v02):
    obj = bpy.data.objects[OBJECT]
    set_value(obj, "Resolution", args.test_resolution)
    baseline = snapshot(obj)
    for name in NEW_INPUTS:
        check(r, "generator.live_input_" + name.replace(" ", "_"), name in original,
              default=original.get(name))
    set_value(obj, "Secondary Strength", 0.)
    disabled = snapshot(obj)
    check(r, "controls.zero_strength_exactly_restores_v02", np.array_equal(disabled["coords"], low_v02["coords"]),
          evaluated_v02_sha256=low_v02["coordinates_sha256"], disabled_v03_sha256=disabled["coordinates_sha256"])
    set_value(obj, "Secondary Strength", original["Secondary Strength"])
    for name in NEW_INPUTS:
        set_value(obj, name, 0.)
        sample = snapshot(obj)
        bounds(r, sample, "control_" + name.replace(" ", "_"))
        check(r, "controls." + name.replace(" ", "_") + "_changes_actual_geometry",
              sample["coordinates_sha256"] != baseline["coordinates_sha256"])
        set_value(obj, name, original[name])
    mod, sockets = inputs(obj)
    maximum_strength = min(2., float(sockets["Secondary Strength"].max_value))
    set_value(obj, "Secondary Strength", maximum_strength)
    high = snapshot(obj)
    bounds(r, high, "maximum_supported_secondary_strength")
    check(r, "controls.maximum_strength_was_applied",
          abs(high["controls"]["Secondary Strength"] - maximum_strength) < .0001,
          requested=maximum_strength, observed=high["controls"]["Secondary Strength"])
    set_value(obj, "Secondary Strength", original["Secondary Strength"])
    seed_name = "WORLD_SEED"
    base_grid = height_grid(baseline, args.test_resolution)
    r["seed_tests"] = []
    for seed in (7, 12345, int(original[seed_name]) + 1):
        set_value(obj, seed_name, seed)
        seeded = snapshot(obj)
        bounds(r, seeded, "seed_" + str(seed))
        grid = height_grid(seeded, args.test_resolution)
        common = np.isfinite(grid) & np.isfinite(base_grid)
        rms = float(np.sqrt(np.mean((grid[common].astype(np.float64) - base_grid[common]) ** 2)))
        delta = values(seeded, "secondary_delta_m")
        protection = values(seeded, "primary_protection")
        check(r, "seed_" + str(seed) + ".changes_terrain", rms > 1, rms_height_change_m=rms)
        check(r, "seed_" + str(seed) + ".protected_mask_has_zero_detail",
              delta is not None and protection is not None and np.all(np.abs(delta[protection >= .99999]) < .001))
        r["seed_tests"].append(dict(seed=seed, rms_height_change_m=rms,
                                    vertices=seeded["vertices"], faces=seeded["faces"]))
    set_value(obj, seed_name, original[seed_name])
    repeated = snapshot(obj)
    check(r, "seed_and_controls.repeat_exactly", repeated["coordinates_sha256"] == baseline["coordinates_sha256"])
    for attr in NEW_ATTRIBUTES + ("TRANSITION_CANDIDATE",):
        a, b = values(repeated, attr), values(baseline, attr)
        check(r, "seed_repeat.attribute_" + attr, a is not None and b is not None and np.array_equal(a, b))


def main():
    args = parse_args()
    start = time.perf_counter()
    current_path = Path(bpy.data.filepath).resolve()
    paths = [current_path, args.previous_blend.resolve()]
    before_hashes = {str(p): file_digest(p) for p in paths}
    r = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
             expected_blend=str(args.expected_blend.resolve()), loaded_blend=str(current_path),
             actual_baseline_blend=str(args.previous_blend.resolve()), checks=[], failures=[],
             method="Paired actual evaluated meshes from V03 and saved V02; projected-area density; no blend writes.")
    initial_hash = None
    try:
        check(r, "file.final_v03_actually_loaded", current_path == args.expected_blend.resolve())
        current = snapshot(bpy.data.objects[OBJECT], topology=True)
        initial_hash = current["coordinates_sha256"]
        original = current["controls"]
        r["original_inputs"] = original
        bounds(r, current, "default")
        bpy.ops.wm.open_mainfile(filepath=str(args.previous_blend.resolve()))
        check(r, "file.actual_v02_loaded_for_comparison", Path(bpy.data.filepath).resolve() == args.previous_blend.resolve())
        previous = snapshot(bpy.data.objects[OBJECT], topology=True)
        check(r, "baseline.expected_saved_v02_inventory",
              previous["vertices"] == 641010 and previous["faces"] == 639259
              and previous["controls"].get("Resolution") == 801,
              vertices=previous["vertices"], faces=previous["faces"],
              resolution=previous["controls"].get("Resolution"))
        actual_baseline_comparison(r, current, previous)
        # Reuse the independently established topology/opening validator. It
        # computes exact surface-area weights from actual polygon geometry.
        spec = importlib.util.spec_from_file_location("v02_validator", PREVIOUS / "validate_revision.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.topology_check(r, current, 10000., float(original["Transition Depth"]))
        check(r, "preservation.exactly_three_transition_openings",
              len(r["topology"]["intentional_openings"]) == 3)
        density_quality(r, current, previous)
        set_value(bpy.data.objects[OBJECT], "Resolution", args.test_resolution)
        low_v02 = snapshot(bpy.data.objects[OBJECT])
        del previous, current
        bpy.ops.wm.open_mainfile(filepath=str(current_path))
        parameter_tests(r, args, current_path, original, low_v02)
    except Exception:
        r["exception"] = traceback.format_exc()
        r["failures"].append("validator_exception")
    finally:
        try:
            bpy.ops.wm.open_mainfile(filepath=str(current_path))
            restored = snapshot(bpy.data.objects[OBJECT])
            check(r, "restore.final_blend_actually_open", Path(bpy.data.filepath).resolve() == current_path)
            check(r, "restore.saved_geometry_unchanged", restored["coordinates_sha256"] == initial_hash,
                  initial_sha256=initial_hash, final_sha256=restored["coordinates_sha256"])
            r["source_file_sha256"] = {}
            for path in paths:
                after = file_digest(path)
                r["source_file_sha256"][str(path)] = after
                check(r, "readonly." + path.stem + "_file_bytes_unchanged", after == before_hashes[str(path)])
        except Exception:
            r["restore_exception"] = traceback.format_exc()
            r["failures"].append("restore_exception")
        r["passed"] = not r["failures"]
        r["duration_seconds"] = round(time.perf_counter() - start, 3)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf8")
        print("SECONDARY_VALIDATION " + json.dumps(dict(passed=r["passed"], checks=len(r["checks"]),
              failures=r["failures"], duration_seconds=r["duration_seconds"], output=str(args.output))), flush=True)
        if "exception" in r:
            print(r["exception"], flush=True)
    if not r["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
