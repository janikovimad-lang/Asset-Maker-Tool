# Authoring preflight and export verification

```sh
python -m amt preflight examples/handoff.json
python -m amt deliver examples/handoff.json --out out/handoff --include-dependencies
python -m amt asset-contract out/handoff/build finish --role height --texel 44 30
python -m amt asset-contract out/handoff/build lumen_burst --role emission --frame 3 --texel 23 23
python -m amt asset-contract out/handoff/build basin_cache --role height --frame 4 --texel 21 32
python -m amt asset-contract out/handoff/build motion --role model --clip wave
python -m amt asset-contract out/handoff/build metal_contact
```

The example delivers a material, animated model, VFX atlas, audio and fluid data together.

## Before building

Read ready, build_order, issues and missing_backends. Resolve references, required parameters, incompatible data families and unavailable dependencies before generating geometry or textures. Static preflight cannot establish visual quality or validate every external decoder.

## Output contract, schema 1

Use `python -m amt asset-contract DIR ID` or AssetBundle(DIR).contract(ID). Inspect actual paths, role metadata and hashes.

| Output | Inspect |
|---|---|
| Geometry, rig, animation | GLB units, axes, levels, clips and transforms |
| Material or texture | PNG precision, color space and channel roles |
| Sprite and VFX | Top-left pixel rectangles [x,y,w,h], padding and frame times |
| Audio | Codec, rate, channels and duration per take |
| Fluid | Co-registered maps, time samples, geometry and decoding rules |

Frame indices start at zero. --texel X Y addresses a sample inside the frame. Without --frame, atlas sampling uses the first frame and standalone maps use file coordinates. Compare the reported hash with the file read by the host. Check the host's conversions, interpolation, compositing and playback.

## Profiling

Inspect the build profile in delivery.json and compare changes on the same inputs. Verify output roles again after optimization. See [quality checks](QUALITY.md) and [optimization](OPTIMIZATION.md).
