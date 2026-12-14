# Surface anchors and import checks

Run these commands from the extracted project root.

```sh
python -m amt doctor
python -m amt preflight examples/surface_mount.json
python -m amt deliver examples/surface_mount.json --out out/mount
python -m amt asset-contract out/mount/build body --role model
```

## Repeatable attachment

A model.organic anchor can use `{"sensor":{"part":"body","uv":[0.17,0.54]}}` in params.anchors. U goes around the perimeter and V follows the path. Both range from zero to one. Use the exported part name including any instance suffix. Keep the name and UV coordinates stable when rebuilding the profile.

Read surface_anchors.points.sensor in asset.json or the model contract. position_m includes origin adjustment and the part transform. normal is the geometric triangle normal. tangent_u is the direction of increasing U. triangle refers to the part in the base GLB. Apply additional clearance along the normal. Anchors cover the side of an individual sweep at the base level in the rest pose. The application tracks deformation, animation and LOD changes.

## Material controls

For material.procedural, strength changes base color contrast, roughness sets mean roughness, roughness_variation sets its variation and normal_strength controls relief. The last two default to 0.06 and 4. Set either to zero to remove the corresponding variation.

## Atlas import

Save the actual uncompressed bytes from the target importer and compare them with the source.

```sh
python -m examples.check_imported_atlas BUILD ASSET ROLE readback.bin --size WIDTH HEIGHT --frame 15
```

Inspect the source SHA-256, decoded hashes and channel differences. Verify color handling before attributing an import mismatch to the generator.
