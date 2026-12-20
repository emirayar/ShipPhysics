# Odysseyus - Upper Shelf Life v01

Standalone Blender package for the top of the middle rock layer. Cold-water-inspired art assets, not exact reconstructions of identified species. The warmer-coloured lower-garden package is separate future work.

12 assets: three cup-sponge clusters, three fine branching colonies, three low encrusting colonies, and three short algae tufts. Algae are intended only for adequately lit pockets, not the dark lower chamber. Assets are authored in metres, with base-level origins and applied unit scales. Branches/colonies contain overlapping closed shells rather than one boolean-unioned solid; use for visual dressing rather than precision physics.

Open Odysseyus_UpperShelfLife_v01.blend. UPPER_SHELF_LIFE contains the assets; STUDIO_preview_only contains display plinths, typography, camera and lights. Assets are marked for Blender Asset Browser. The studio arrangement is not their export position.

exports contains one FBX per asset, exported at origin with Y up, no studio objects or animation, and embedded colour texture. textures contains four shared 512px base-colour maps, also packed into the blend. Material roughness is 0.72. No emissive materials, external procedural shader dependency, normal maps, animation or LODs in this first package. Unity material setup and in-game validation are still pending; Unity scenes have not been changed by this package task.

manifest.json records dimensions, seeds and triangle counts (1,400-4,600 per asset). The authored mesh check found no boundary/nonmanifold edges or zero-area faces; it does not test intersecting shells. UpperShelfLife_Overview.png is the inspected studio render.

build_pack.py contains reproducible seeded geometry builders and is also stored as a Blender text block. Run only in an empty file: it deliberately refuses a populated scene. Change its output directory before generating another revision. It is a script-driven builder, not an interactive Geometry Nodes modifier.
