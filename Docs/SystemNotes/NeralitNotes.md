# Neralit: sparse upper-layer placement

Source: Odysseyus/work/neralit/Odysseyus_Neralit_Mineral_v02.blend.
Six original standalone rose-red mineral meshes exported separately to FBX; studio objects excluded. URP Lit materials approximate the three original colors, metallic and roughness values. Blender procedural texture detail is not baked.

The current upper pass uses seed 849231, 50 sites across 25 Upper mesh chunks, 3-6 specimens/site, 12 m site radius, 180 m minimum site separation, 1.5 m minimum specimen separation, and a 40 degree maximum slope. Largest local dimension is 0.18-0.65 m. Purity is 0.12-0.35, independent of appearance. These are initial tuning values, not previously agreed exact numbers.

Only explicit Upper colliders are sampled; no middle/lower placements are generated. The saved field is static scene content, not regenerated at runtime. Each specimen has its own persistent ID, site, surface, formation, size, and purity. Sampling, depletion and laboratory gameplay are not implemented by this import.

Select Distribution.asset to tune parameters. Future middle/lower presets increase density, size, and purity with overlapping ranges; they are planning values only. Upper generation deliberately refuses to overwrite an existing field, preserving hand edits and saved IDs. A new seed or changed settings does not change existing specimens until explicit regeneration. Terrain changes require validation and reviewed repositioning.

Tools > Odysseyus > Neralit provides import, placement and validation commands. Source scene backups are stored outside Assets under Backups/Neralit. To inspect individual specimens, expand Neralit - Upper Sparse > Upper Site ... and frame a specimen. Sizes are intentionally small relative to the 10 km world.
