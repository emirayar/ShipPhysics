# Underwater map v02 - sand and sediment

Scene: Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity. Continued from v01 without changing its scene or shared materials.

Twelve existing terrain sections use new slope-aware sediment materials. World-space colour variation and distance-faded shallow ripple shading retain the existing depth lighting. Vertical shelf faces retain rock shading.

255 shallow rock-foot deposits conform to the actual terrain colliders. Their combined static mesh has 78,540 triangles, one material, no collision, and no cast shadows. This is visual sediment, not a terrain deformation or particle simulation. Outer normals blend into the underlying terrain to reduce visible seams.

Editor menus: Tools > Odysseyus > Underwater Map v02. Apply is guarded against repeated execution; Verify and Render can be run again. The checks cover geometry, shader errors, upward normals, vertical descent, and 29 sampled rock-route locations. Performance and full vehicle traversal are not benchmarked.

Previews: MapPreviews/v02. The existing inspection light is used for the lower preview.

## Ocean navigation boundary
Playable square is X/Z -5000 to +5000 metres. The observer-following 20 km water surface and demo seabed are unchanged.

OceanMapBoundary shows a warning immediately outside the square. Return is based only on shortest horizontal distance to the square: at 150 metres outside, the ship teleports 200 metres inside, faces inward and clears linear/angular velocity and prior drive controls. There is no timer or autopilot. Corner distance uses the Euclidean distance to the corner. Normal player input resumes immediately.

The physical hull and walkable proxy move together. Attached/near-deck passengers keep their ship-relative position; helm/ladder rotation caches and camera state are refreshed. External swimming actors are not transported with the ship.

Tools > Odysseyus > Ocean Boundary > Verify checks all eight edge/corner directions, absence of a time trigger, inward orientation, velocity reset, passenger-relative position and CharacterController enabled state. Full play-mode camera/ladder and player-on-deck integration still need an interactive traversal. BoundaryTeleportValidation.txt contains the current test result; older boundary validation files refer to the superseded autopilot version.
