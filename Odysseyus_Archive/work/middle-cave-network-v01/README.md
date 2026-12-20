# Odysseyus — Middle Rock Cave Network v01

`Odysseyus_Middle_Caves_v01.blend` contains the existing V08 Upper generator and a separate procedural Middle cave system. Sea level is Z=0; all distances are metres.

## What is generated

- Eight independent networks, 195 graph nodes, 210 connections, 23 graph cycles and 66 dead ends with the default seed 849231.
- Approximately 88.6 km of curved passages. Chamber forms range from small fissures to caverns over 300 m across.
- Six entrances at surveyed deep lows, approximately 327–344 m below sea level. Their 210 m surrounding rings rise by a median 202–250 m.
- Two closed Middle networks and one deep shaft reserved for a future Lower connection. No Lower environment or environment assets are generated.
- Twenty-five 2 km solid rock modules. Each has the exact Upper samples as its top boundary and subtracts only nearby cavity networks.

The original Upper Geometry Nodes modifier is retained. A second, removable `MIDDLE_ENTRY` modifier cuts only the six local mouths. Disabling it restores the original Upper coordinates and topology exactly. The original V08 file and the initial open-state snapshot are preserved in `inputs/Upper_active_snapshot.blend`.

The rock modules omit their redundant Upper contact faces from display, avoiding overlapping surfaces at the entrances. Their Geometry Nodes modifier retains the closed Boolean solid upstream; enable **Include Upper Contact Surface** when a separate closed rock mesh is needed for export.

## Editing

Open the 3D View sidebar (`N`) → **Middle Caves**. Change the seed or parameters and click **Regenerate Middle**. Graph changes are explicit regeneration operations; the 17 controls are not decorative Geometry Nodes sockets. Editable curve splines, chamber point attributes, local SDF node groups and rock Boolean node groups remain available in their own collections.

If the sidebar is absent after reopening the file, open the embedded `middle_controls.py` in Blender's Text Editor and run it once. The source files beside the blend are the editable generator package.

The main scene is rock with actual subtracted cavities. **Switch Cave Inspection** switches between this world and the separate **REVIEW / cavity network inspection** scene. The coloured forms in that inspection scene represent empty space, not an additional rock layer.

## Pipeline

`plan_network.py`: deterministic graph planning, Upper topographic minima and geological sampling, protected dead ends, loop edges, variable curved passages, entrance and future exit roles.

`build_middle.py`: native curve paths and instanced chambers → irregular macro deformation → sparse SDF per network → zero-isosurface → modular rock differences. SDF voxel sizes are 2.5 m for the narrowest entrance network and 3.8 m elsewhere. There is no high-resolution voxelization of the entire world.

`middle_controls.py`: in-file controls and explicit regeneration.

The current Upper fault-density field is zero. The generator respects this value and additionally infers fracture alignment from the actual terrain gradient; it does not pretend the existing scene contains a populated fault field.

## Verification

`graph_validation.json`: reproducibility, changed seed, graph connectivity, endpoint continuity and entrance terrain measurements.

`geometry_validation.json`: each generated cavity is a single connected surface; sampled tunnel centrelines remain inside the void. Original Upper coordinate and topology hashes match with its entry modifier disabled.

`rock_entry_validation.json`: checks all six mouth centres, all 25 rock modules and 186 chamber centres in the subtracted void. Retained original Upper vertices have exactly zero height displacement. The cavity check samples 1,582 passage-centreline positions and finds no blocked sample.

The sparse volumes remain procedural; the evaluated QA arrays in `inputs/cavity_*.npz` are inspection caches only. Regeneration resamples the current Upper geometry into `inputs/upper_current_survey.npz` while retaining the original survey and snapshot.
