# Asset Optimization

## Model

`model.optimize`: core, uncompressed self-contained GLB with one buffer. It removes unreferenced accessors, views, textures, materials, images and samplers; merges identical descriptors and byte-identical buffer views; narrows eligible uint32 index accessors to uint16 (maximum index 65534). Names and opaque extras in retained records are preserved; names on duplicate descriptors must match to merge. Nodes, mesh primitives, morph target references, transforms, inverse bind matrices and animation channel topology are retained. Meshes are not merged or decimated. All glTF extensions are rejected, including otherwise harmless ones, because their references are not generically remappable. Sparse or compressed geometry is unsupported by the existing inspector. Custom indices in opaque extras cannot be remapped: do not use this optimizer on a proprietary extras reference contract without checking it.

By default embedded image payloads are unchanged. `max_texture_size` opts into downsampling eligible plain 8-bit RGB/RGBA/L PNG textures with a known unambiguous role. Color uses linear-light, alpha-aware resampling; normals are renormalized; data maps are linear. Images with metadata, unsupported encodings/modes, conflicting roles or already small dimensions are left unchanged with reasons in `optimization.json`. The limit is a best-effort target, not a guarantee. A larger candidate model falls back to original bytes. The report compares original and final file sizes, counts, bounds, geometry counts and skin/clip status. Source with `asset` retains known inline spatial metadata (e.g. sockets), but additional LODs are separate assets and not automatically copied. File source receives a fresh authoring report; copy external mount/collider metadata separately.

## Animation

`animation.reduce` also compacts GLB. The default tolerances are 0. Translation/scale simplification uses the maximum Euclidean residual at original linear keys; since the difference is piecewise linear, it bounds that local channel throughout each interval. STEP preserves discontinuities and endpoints exactly. Rotations default to identical constant tracks only; explicitly setting `rotation_tolerance_deg` enables sampled SLERP reduction. It checks all original keys and quarter points between them, not every possible instant. The tolerances are local to the node; long skeletal chains can amplify errors, so also review world-space motion. CUBICSPLINE, morph-weight tracks and ambiguous shared samplers are retained, not reduced. Preserve original clips and use `animation-inspect` on copies.

## Texture

`texture.optimize` accepts single-frame PNG RGB/RGBA/L/16-bit grayscale. Without resizing, verifies exact decoded pixels and preserves ancillary metadata by copying the original if present. With `max_size`, performs downsampling with aspect preserved; `role` explicitly chooses color (sRGB, straight alpha), normal (XYZ), or data (linear). 16-bit grayscale resizing and metadata-bearing resizing are rejected. No atlas-aware resize, KTX2/Basis, texture transcoding or GPU-format compatibility claims. Do not resize a packed VFX atlas without recalculating frame rectangles and padding.

## Audio

`audio.compress` needs local FFmpeg with FLAC or libvorbis support, discovered by PATH. PCM16/24 mono/stereo WAV inputs; sample rate retained. FLAC is decoded and compared sample-for-sample, including channel count and length. Ogg Vorbis is lossy (quality 0–10, default 5); decoded PCM is compared with source with minimum SNR threshold (default 15 dB). Rejects changed sample counts/rates and inadequate SNR. Encoded audio may be larger for very short inputs, so use the report and select the best output. Numerical metrics are not a perceptual evaluation or certified true-peak measurement. WAV/loop metadata are not copied; keep timing metadata externally and verify loops in the target application. No codec is forced on any engine.

## Inventory

`python -m amt optimization-inventory build-directory` validates manifest hashes, groups exact duplicate files and identifies equal embedded image bytes across GLBs. It does not delete or externalize content; repeated image reference bytes may not equal actual repeated stored bytes. Do not sum those counts with duplicate file bytes.
