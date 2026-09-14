# Lower Garden — Unity demo integration

Active target: Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity.

15 Blender variants imported as metre-scale Y-up prefabs with two shared mesh LODs. Unlike the older upper pack, these FBXs already import Y-up; do not apply another -90-degree rotation.

Generator menu: Tools > Odysseyus > Lower Garden.
1 imports the pack; 2 rebuilds the demo ecology and clustered visual deposits; 4 validates material keywords; 3 verifies geometry and renders temporary lit/dark inspection views.

Settings: Assets/Ship/LowerGardenLife/Settings.asset. Seed 91371; 1.7m cells, 54m habitat regions, 12m patch variation. Barren threshold 0.39, density 0.70, minimum surface normal Y 0.78. Demo only, bounded to +/-115m. World-sized streaming is not implemented here.

247 attached colonies, all supported by lower rock surfaces. Five family counts: 12 fans, 29 tube sponges, 58 feathers, 63 crown polyps, 85 tunicates. Deterministic jittered cells, variable density, species patches and empty regions. Accurate LOD0 proxy raycasts and uneven-footprint rejection run only during editor generation; query colliders are discarded afterward. Runtime objects share prefab meshes/materials and use LODGroup.

48 rose Neralit crystals in four 12-member deposits. Each is placed independently against actual exposed rock geometry, within a compact cluster. Clear main route retained. Prismatic flat facets, smooth translucent URP Lit rose material and very weak emission. This is a glass-like transparent material, not physical refraction. No added point lights. Existing visual-only deposits remain visual-only; extraction/sonar gameplay is unchanged.

URP 17 material validation requires an emissive GI flag to retain the emission shader keyword. BakedEmissive is used as the material flag; no light bake was performed and no realtime environmental lighting is added. Emission is confined to the intended plant tips/rims and weak crystal surface emission.

Old blue crystal objects and lower placeholder sponge/encrusting shapes are disabled in the demo. Their source assets remain intact. A pre-change scene backup was saved.

Verification: 48 crystal bases within 4.6cm of actual host surfaces, upper bodies at least 28.7cm clear, all 247 colony anchors on lower rocks, no added ecology colliders, no active old blue crystals. Reports and previews: MapPreviews/LowerGardenLife. Preview lighting is temporary and restored after capture.

## Density revision — 2026-09-14
Supersedes the initial population counts above: 1,020 lower rock objects (477 added, including 46 large rocks); 1,800 colonies (84 fans, 282 sponges, 427 feathers, 492 polyps, 515 tunicates). Cell spacing 1.05m, barren threshold 0.25, density 1.0, minimum normal Y 0.73, cap 1,800. Four deposits and all 48 crystals retained and revalidated. New rocks use the same shared library and two LODs, reserve mineral host areas, and stay outside the central 24m corridor. Menu 5 rebuilds the added rock patches; menu 2 then regenerates life. Density.txt and Verify.txt passed. Runtime frame rate has not been profiled for this increased population.

Latest ecology expansion supersedes these counts and the central corridor rule: see Assets/Ship/BushLife/README.md. Lower colonies 4,200 plus 1,350 bushes; upper colonies 1,208 plus 650 bushes. Both levels have widespread raised shells. The lower center has 161 additional rocks and may be populated by life.
