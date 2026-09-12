# Underwater map v01 - editable environment blockout

Working scene: Assets/Scenes/Odysseyus_UnderwaterMap_v01.unity

Created with Save As from the open ShipWalkthrough scene, including its unsaved state. The original scene file was not saved or changed. Original seabed objects remain disabled under the map root in the copy. All map materials and meshes live in this folder. No original shared assets or project settings were changed.

Geometry: approximately 240 x 240 metre upper shelf, 310 x 310 metre lower basin; winding open rift; a bridge; closed shelf meshes; supporting outer buttresses and interior columns; grouped rubble, sponge placeholders and visual Neralit clusters. This is a first environment blockout, not final art. Map edges and repeated rock silhouettes need later refinement.

Root: UNDERWATER MAP v01. All groups are editable. Two disabled preview cameras and an enabled temporary inspection spotlight are under 05 Preview cameras and temporary light. The spotlight is an art preview aid, not a gameplay system. The existing FPS camera remains enabled.

Use Tools > Odysseyus > Underwater Map > Render Previews to render upper/lower images to the project MapPreviews directory. Build and Refine commands refuse duplicate execution to preserve manual edits.

Validation: saved and reopened the scene; 30 raycasts checked shelf, floor and ceiling; 29 radius-2m clearance samples checked the lower route; a radius-1.2m spherecast checked the descent at z=-35; all map mesh/material references valid; map shader has no reported compilation diagnostics. 289568 rendered triangles, 1818 renderers, 689 colliders before later edits. Runtime FPS has not been profiled; later asset consolidation/LOD work may be needed.

Source scene SHA256 before and after:
20A4B5D07A11CFF4925758D539B92A2C868A94B8193A2A5934297DA61AAEB176
