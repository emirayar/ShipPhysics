# Procedural underwater rocks

First rock-generation foundation for the underwater environment kit. It is not a complete underwater art pack yet.

Open `Assets/Scenes/Underwater_Rock_Lab.unity` for six samples. Select a rock and edit the ProceduralUnderwaterRock component:

- Seed controls repeatable variation.
- Size sets width, height and depth in metres.
- Irregularity changes the overall silhouette.
- Fracture clips broad planes into one continuous rock mass.
- Rock Material is shared between many rocks.

Use the component's context menu **Generate / Update Rock**, or **New Seed and Generate**. Geometry is generated in Edit Mode and stored under Generated. Runtime does not generate meshes. Changing inspector values alone does not rebuild the mesh. Duplicating a sample then generating assigns it independent mesh assets.

Each rock has one closed surface, a bottom-centred pivot, 5120-triangle LOD0, 320-triangle LOD1 and a separate 320-triangle static MeshCollider. Different LODs use the same shape function; profile LOD transitions before final release. Generated objects can be saved as prefabs using Unity's normal prefab workflow.

Two initial tileable 512px textures encode colour in RGB and surface height in alpha. The triplanar shader projects them in world space; no per-rock UV unwrapping is required. These are starter procedural materials intended for later art refinement, not final scanned textures. The common shader and textures can be replaced without rebuilding the rock silhouettes.

Tools > Odysseyus > Procedural Rocks > Verify and Render Lab checks deterministic generation, dimensions, outward winding and degenerate triangles and writes MapPreviews/Procedural_Rock_Lab.png. Six examples validated. Frame-time profiling has not been performed.

The rejected Blender wall, its preview group, and its Unity WallA assets were removed. The rejected Blender files and source scripts were sent to the Windows Recycle Bin. ShipWalkthrough.unity remains unchanged.

The working map Odysseyus_UnderwaterMap_v01 now uses 797 rock instances, including 18 large landmarks. These share 16 seeded mesh pairs and two landscape materials under MapLibrary. 669 previous rocks are retained disabled under the landscape root; the scene before population is saved as Odysseyus_UnderwaterMap_BeforeProceduralRocks.unity. Landscape materials use broader world-space texture projection and macro variation; the lab materials retain their accepted settings.

Verify Populated Map checks 29 sampled lower-route locations against new rock colliders, the vertical descent clearance, and mesh/material references, then renders both previews. This is a structural check, not a full submarine navigation or performance test. ShipWalkthrough.unity remains unchanged.
