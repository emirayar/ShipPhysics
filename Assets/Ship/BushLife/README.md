# Ecology expansion — 2026-09-14

Working scene: Odysseyus_UnderwaterMap_v02. Scene changes made through Unity MCP editor menu commands. Original scene and prior Blender packages preserved; backup scene BeforeFullEcologyExpansion saved.

## Bush pack
Odysseyus_BushLife_v02.blend contains 24 models: six color families, each with three ordinary forms and one dense form. Dense forms have 24 main stems and a wider, approximately 1.6m tall modeled canopy; they are not scaled copies of the ordinary mesh. Four lower families: rose, turquoise, gold, violet. Two upper families: olive, burgundy. Closed thick frond blades, no external texture dependency. 48 FBXs (LOD0/LOD1), normalized metre-scale Y-up prefabs in Assets/Ship/BushLife.

BushLife/Settings.asset controls seeds, spacing, scale ranges, large probability and per-level budgets. Normal scale 0.65–1.55, large scale 1.7–2.6 with 22% probability; dense models also occur in both ranges. Small horizontal proportion variation is applied. Upper population 650, lower 1350, including 473 dense variants in the final generation. Lower tips/frond ends emit weakly; bodies rely on incident light. No realtime point lights attached.

## Existing colonies
Upper population 1,208; lower 4,200. Upper scaling expanded toward 2.4x with footprint constraints, lower range 0.65–2.65x weighted toward ordinary sizes. Positions are measured against rock/shell render geometry. Crystal placements remain four clusters of twelve rose Neralit crystals.

## Geology and raised layers
161 rocks now fill the previously excluded lower central strip. Lower total 1,181 rock objects. The previous empty 24m corridor is no longer a placement requirement.

Solid raised layers cover 221/254 upper rocks and 1064/1181 lower rocks. They have an actual top, buried bottom, and explicit edge walls. Exposed thickness 12–18cm; total including embedded base 13.5–19.5cm. Smooth scalar clipping defines the outline, and point-contact patches are separated before extrusion. Geometric edge manifold and thickness checks are implemented. Colors differ slightly by level. Host rock LOD0 is retained to a smaller projected size (.008) so the fitted layer does not visibly separate from a coarser host mesh nearby.

## Menus
Tools > Odysseyus > Ecology Expansion:
1 imports bushes; 2 adds the center rocks and adjusts ecology settings (one-time guard); 3 builds widespread shells; regenerate upper/lower life after changing shells; 4 places bushes; 5 verifies and captures upper/lower lit and lower dark previews; 6 repairs legacy point-contact shells; 7 clamps thickness and adjusts host detail thresholds.

The live scene contains no permanent preview lights/cameras added by this workflow. Captures in MapPreviews/EcologyExpansion use temporary inspection lighting, restored afterward. Generator and mesh/surface verification passed; runtime frame time has not been profiled at this new density. This is still a demo bake, not full-world streaming.
