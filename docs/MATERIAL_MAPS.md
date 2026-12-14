# Material map contracts

Use basecolor as sRGB. Treat ORM as linear data with red for ambient occlusion, green for roughness and blue for metallic. Keep normal maps in data space. Read the exported maps object before assigning textures.

## Procedural detail

[material.detail](best_practices/recipes/material.detail.md) requires style. Set size from 64 to 2048 pixels, default 512. Use an unsigned 32-bit seed, tile_m from 0.05 to 20 metres and relief_mm from 0 to 100. Choose wear, tint and relief independently. Rusted steel varies oxidation and metallic response. Plaster uses pores and asphalt uses aggregate. Compare the result under several light directions. Opposite edge pixels are neighbouring periodic samples and can differ.

## Layering

[material.layered](best_practices/recipes/material.layered.md) combines a base and 1–8 layers. Declare all dependencies. Use opaque square materials with matching tile_m. Check mask polarity and adjust opacity before changing the underlying surface.

## Photographs

[material.photo](best_practices/recipes/material.photo.md) applies EXIF orientation to a licensed local square image. seam_width ranges from 0.05 to 0.48 with a default of 0.22. Check half-tile offset blending for ghosting. Lighting in the original photograph can cause misleading relief.

## Channel packing

[texture.channels](best_practices/recipes/texture.channels.md) packs 8-bit RGB or RGBA from constants in [0,1], image channels or asset references. Use invert only when the target convention requires it. Inspect the decoded samples without color correction.

## Baking and preview

Use Blender Cycles on CPU for texture.bake_ao. Supply one static GLB mesh with UVs in [0,1]. Prefer separate islands. Use a power-of-two size from 64 to 2048 and a 1–32 pixel margin. Check seams and occlusion in material-preview.
