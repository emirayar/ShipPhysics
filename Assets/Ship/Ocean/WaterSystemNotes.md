# Odysseyus water prototype

The scene uses the project's own URP water shaders. No paid package is required.

## Controls

- Play, then click the Game view to capture the mouse.
- WASD and mouse: walk or swim toward the view direction.
- In water: Space ascends, left Ctrl descends.
- F6: jump to a dive test position outside the ship.
- R: return to the saved ship spawn.
- E near the bridge wheel: enter/leave helm. W/S: hold ahead/astern power; A/D: rudder. Throttle returns to neutral unless the hold lever is active; rudder keeps its angle. Space at the helm centers it.
- Tab while helming: switch FPS/chase camera. Esc releases the mouse and returns engine input to neutral; click to resume.

## Setup and tuning

`Ocean` owns wave amplitude, wavelength, speed, depth, visibility density, and the dry interior bounds. `SampleHeight` is the shared water-height interface used by buoyancy. The surface shader uses the same two-wave formula.

The URP renderer's `Odysseyus Underwater` full-screen pass applies distance attenuation and depth darkening, using the depth buffer. Depth and opaque textures are enabled on the pipeline and cameras. The surface uses the opaque texture for approximate refraction.

The water is a rendering/gameplay volume extending 80 metres below sea level. The test seabed is roughly 50–65 metres below world zero. It is not a full fluid simulation.

## Current limits

- Buoyancy and moving-platform transport are enabled. Prototype engine/rudder and a helm-only chase camera are enabled.
- Dry interior exclusion is a conservative box attached to the ship, not an exact watertight hull or flooding simulation. Retune it when hull dimensions change.
- Underwater visibility is a screen-space approximation; transparent objects do not provide full depth information. No planar reflections, caustics, or shore foam yet.
- The seabed is a bounded test area. Swimming has no oxygen, health, or underwater audio yet.
- Renderer and shader errors were checked. Surface/underwater images, wet/dry/depth queries, idle swimming, and reset were verified. Full manual gameplay and target-hardware performance testing remain.

## Buoyancy

`Ship Physics Hull` is the dynamic body: 600,000 kg prototype mass, three approximate box colliders, 15 lift points at local y=-3.2 m, and center of mass at y=-1.2 m. At sea level -1.5 m the target immersion is 1.7 m. Lift and velocity damping are applied at each point using the same waves as the visible water.

`Odysseyus v06` is a kinematic collision/visual proxy following the interpolated dynamic body. Its detailed concave interior colliders are retained for doors and stairs. Hull/proxy/player collision pairs are ignored to avoid self collisions and solid boxes blocking rooms. Detailed moving-collider cost needs profiling on target hardware.

The FPS controller carries a supported character using a ship-local anchor, keeps the camera upright, and inherits point velocity when jumping. Reset returns to the ship's current position. The underwater dry volume follows the same moving ship.

Setup: Tools > Odysseyus > Set Up Buoyancy (Edit Mode).
Balance verification: Tools > Odysseyus > Verify Buoyancy Balance (Play Mode); simulates a separate local physics scene with an initial tilt and height offset, then waves.
This is a sampled buoyancy approximation, not displaced hull volume, flooding, cargo mass distribution, or hydrodynamic propulsion.

Verified 2026-09-07: isolated 30-second calm recovery reached y=0 and zero tilt/speed; a further 30 seconds of waves produced 0.0819 m vertical range and 0.430 degree peak tilt. In the live scene, idle ship-local position was stable to displayed precision. Frame-stepped CharacterController ascent reached D3 y=7.225 and D4 y=10.825 while the ship was moving; reset also returned to the moving ship. Console contained no errors after runtime tests. Manual keyboard/jump feel and vertical ladder interaction are not covered by these checks.

## Helm and propulsion

The existing bridge wheel is the interaction point (E within 2.2 m of the standing position on D4). The character stays at the wheel while controlling the vessel, and returns to walking when leaving it. Tab has no camera action away from the helm. The former overview camera was removed from the scene.

The bow is local -X. `ShipDrive` adds gradually applied forward/reverse acceleration, longitudinal water drag, lateral resistance, and speed-dependent yaw control to the buoyant body. Reverse power is 45% of ahead power. Rudder response reverses in astern motion. Releasing the helm clears key input. Throttle hold preserves engine power when enabled; rudder keeps its angle. The left console lever toggles emergency braking; the right toggles throttle hold. This is a handling prototype, without engine sound, propeller wake, or detailed rudder hydrodynamics.

The chase camera follows the ship heading with an upright horizon. Camera framing and helm standing position can be tuned on `ShipHelm`. Setup menu: Tools > Odysseyus > Set Up Helm. Play Mode verification: Tools > Odysseyus > Verify Ship Drive.

Verified 2026-09-08: isolated drive simulation passed ahead (4.72 m/s), starboard and port yaw (+/-0.035 rad/s), neutral coasting (0.289 m/s after 30 s), and reverse (-2.56 m/s). Final tilt was 0.11 degrees. Runtime entry/exit and camera gating passed with exactly one active camera; both helm FPS and chase-camera screenshots were inspected. Keyboard handling feel still needs a human playthrough.
Helm chase camera update: mouse orbits around the moving ship; scroll zooms between 45 and 140 m, elevation limited to 12-75 degrees. Orbit is remembered across Tab toggles. Wheel visual rotation corrected: positive/starboard input turns clockwise when viewed from the helm.
Model update: Odysseyus_Ship_v07.fbx imported; scene vessel is Odysseyus v07. Existing materials and 410 mesh colliders retained. Helm standing point moved +2 m on local X to (-11.25, 10.825, 0), matching the relocated console. Physics body, ocean dry volume, FPS support and orbit camera references were transferred.

