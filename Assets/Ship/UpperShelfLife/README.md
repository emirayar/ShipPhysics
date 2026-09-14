# Upper shelf ecology

Blender source: Odysseyus/work/upper-shelf-life/revision_v02. Twelve metre-scale prefabs: three cups, branches, calcifying crusts and short algae. Import normalizes the pack's baked Z-up coordinates to Unity Y-up and assigns shared URP materials. Do not run the import normalization on unrelated FBX files.

## Use

Open `Odysseyus_UnderwaterMap_v02`. Settings: `UpperShelfEcology.asset`.

Menus: **Tools > Odysseyus > Upper Shelf Life**:
1. Import Pack (only after source model changes).
2. Generate Demo (also regenerates the rectangular region selected in settings).
3. Verify and Preview.

Every generation saves a timestamped scene backup first. Only intersecting ecology chunks are replaced; source terrain, rocks, the lower garden and gameplay are preserved. Rebuild complete 32 m chunks when extending regions: partial regions intentionally clip their boundary chunks. Old generated mesh assets remain because scene backups reference them. Do not delete them until those backups are retired.

## Distribution

World extent defaults to +/-6000 m; **this does not generate terrain or expand the ocean**. Generation region defaults to the existing 230 x 230 m demo. A maximum of 256 chunks per editor operation prevents accidentally baking a whole 12 km world at once.

Absolute cell coordinates and seed produce repeatable jitter, species choice, model variant, rotation and size. 105 m coherent noise creates barren regions, 17 m independent species fields create patches inside occupied regions. Density ramps smoothly out of barren regions. A per-chunk hash-priority budget limits geometry without favouring one edge. Increasing the world extent does not resample interior cells.

Eligibility queries only active upper shelf meshes and upper procedural rocks. A 16 m spatial index accelerates queries against temporary preview colliders made from the **visible high-detail mesh**, not the coarse gameplay collider. Missing surfaces, slopes below 0.65 upward normal and depths beyond 100 m are excluded. These query objects are disposed before saving.

Crusts now use a continuous, world-space material layer on upper rocks, shared by both rock LODs. The earlier flat Blender crust prefabs are retained as source assets but are no longer scattered in the demo. Crusts require rock. Cups, branches and algae respectively have 0.28, 0.12 and 0.22 relative suitability on sediment. Algae are excluded below 85 m. This is art-directed habitat suitability, not a species-level ecological simulation. Lower-level flora is intentionally outside this pack's rules. The existing demo has not been recolonized below the shelf.

The crust layer blends dusty rose, chalky colour variation and the original rock relief through an irregular multi-scale coverage field. It adds no geometry, border strip or overlapping shell. The same seeded regional/patch habitat fields keep barren regions clear. Upright life uses aligned anchors and support checks. The minimum cell separation and capped footprints avoid major overlaps; steep geometry and exceptionally asymmetric meshes still need visual review after source changes.

## Rendering and scale-up

Meshes are combined per chunk and material, with no plant colliders or per-plant updates. Runtime chunk visibility is checked every 0.35 seconds against Camera.main, default 150 m. Ordinary renderer frustum culling remains active. Static shadows are disabled for these small details.

This version is an editor bake with runtime distance culling. Hidden chunks remain in memory; it is **not a complete world-streaming system**. Before populating 100–144 square kilometres, add streaming of baked chunk assets, proper mesh LODs, gradual visibility transitions and target-hardware profiling. The current full-detail meshes are suited to the demo and inspection; do not keep the entire world resident. Surface discovery currently uses this demo's named shelf and rock hierarchy; future terrain chunks must supply equivalent tagged surfaces.

Reports and previews: project `MapPreviews/UpperShelfLife`. Inspection previews use a temporary light which is removed afterwards. The two existing overview cameras are also rendered by the route verification menu.


## Crust visual correction reference
MarLIN / JNCC rock photo: https://www.marlin.ac.uk/assets/images/marlin/species/web/o_litgla3.jpg
Species context: https://www.marlin.ac.uk/species/detail/1314
Reference used for morphology only; no reference photo was imported into game textures. The procedural layer is an art-directed analogue rather than a species-exact simulation.


Crust relief refinement: the material now uses a raised height profile with a small edge shoulder and irregular mineral platelets. Crust apparent thickness and Crust mineral relief control surface-gradient normals. This is lighting relief, not displaced geometry: mesh silhouettes and collision stay the same. Habitat coverage is unchanged.


Real geometry revision: menu 4 Bake Real Crust Geometry subdivides eligible upper-rock LOD meshes and raises their vertices with the existing coverage field (55 mm plus up to 12 mm mineral variation). Source meshes are retained by CrustGeometrySource; per-rock thickness is adjustable there. UV channel 2 stores rest world coordinates to anchor the colour mask. Menu 5 validates displacement and renders a grazing closeup. After moving rocks or changing habitat seed, rebake geometry. Gameplay colliders remain the original coarse rock colliders. This demo bake increases mesh memory/triangles and needs further optimization before full-world rollout.


## Polar substrate placement (current)
Menu 8 Apply Polar Substrate Rules sets bare-sediment suitability to zero for this attached-life pack. ShortAlgae also has an explicit hard-substrate gate, so raising a sediment weight cannot make it grow directly from sand. Existing stones, rock surfaces and raised mineral shells are eligible. Cups and branches are treated as attached forms; specialist soft-bottom fauna should use a separate future profile. No new mobile animals or sediment species are added by this change. Terrain, shell geometry and regional empty areas are retained.

