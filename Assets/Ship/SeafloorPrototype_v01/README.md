# Odysseyus: 1 km seafloor blockout v01

Working scene: Assets/Scenes/ShipWalkthrough_Seafloor_1km_v01.unity
Original retained unchanged: Assets/Scenes/ShipWalkthrough.unity
Original SHA256: 20A4B5D07A11CFF4925758D539B92A2C868A94B8193A2A5934297DA61AAEB176

1000 x 1000 metres, X/Z -500 to +500. Four independent 500 m Terrain tiles, each with a 513 heightmap. Sampled depths: 18-230.2 m below mean sea level (-1.5 m). Water depth is 350 m in the working scene only.

Authored shelf near ship, winding northward valley, deep basin around (-240, 340), rock ridge and landmark spire. The swim-through tunnel is centred at X=100, Z=80, floor depth 38 m, inner span 20 m, inner height 9.5 m, length 28 m. Rocks/tunnel are generated placeholder meshes for scale validation, to be replaced/refined with Blender assets later.

420 deterministic rocks (seed 911), editable individually, two mesh LODs and simplified static colliders. Scatter excludes the main valley lane, ship vicinity and tunnel approach. Research candidates are empty placement markers only. No extraction, purity system or new terrain sonar provider is implemented; existing sonar still uses marked targets, with the 30 m cap preserved.

Use Play then F6 to enter the existing dive test near the ship; WASD to swim, Space up, Left Ctrl down, R to reset. The whole 1 km area is a scale test, not a balanced diving route. There is no submarine controller yet; its clearance was checked using a 4 x 4 x 10 m envelope.

Tools > Odysseyus > Seafloor > Verify Working Prototype reruns geometry checks. Build is guarded against overwriting an existing prototype or operating on the original scene. Scene copies share the existing ship materials/prefabs; only new seafloor assets and scene-local settings were edited. Previous seabed objects remain disabled in the working scene.

Validation completed in Editor and Play Mode: 1156 terrain raycasts; 2052 matching seam heights; vehicle envelope across tunnel; inside roof collider; actual player CharacterController moved through 56 m tunnel approach/passage; water classification at 215.8 m; existing sonar online. No Console errors in the Play check. No frame-time or standalone-build benchmark was performed.

Current scope: geometry blockout and basic materials. Final geological detail, lighting at depth, terrain edge treatment and full-world streaming remain future work. Preview overview temporarily hides the ocean to expose terrain; it is not a gameplay visibility setting.
