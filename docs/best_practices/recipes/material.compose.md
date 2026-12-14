# material.compose — Best practices

Compose physically scaled scalar fields and independently authored PBR channels into material layers with explicit output maps.

**Role:** Composable material authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../ARTISTIC_MATERIALS.md) · [source](../../../amt/universal_material.py)

## Decision and authoring strategy

**Use when:** Start with an editable detail foundation or build a custom PBR tile from independently controlled physical channels.

**Limitations:** Choose a specialized shader for transmission or layered runtime shading; arbitrary tangent frames and near-grazing normal detail still require review.

**Parameter strategy:** Pick tile_m then size; make field cells at least 4 texels wide, start with macro structure, add micro relief and masked partial layers last.

**Acceptance checks:** Check 2x2 repeat, actual height encoding, separate ORM equality and target normal/tangent convention; evaluate lighting not only color.

**Alternatives and composition:** material.pbr for measured maps; material.layered for simple blending; material.optimize after approval.

## Actual interface

**Outputs:** basecolor.png, orm.png; optional normal.png, physical 16-bit height.png, emission.png (sRGB), separate ao/roughness/metallic and layer masks. Map contract and field, layer and channel diagnostics in asset.json.

**Limits:** Square material tiles. Procedural field lattices repeat; review seams in images and dependencies. Physical heights are composited before normal derivation; independently authored source tangent detail is retained approximately. MASK and BLEND describe coverage. Runtime transmission, refraction and displacement require separate target workflows.

| Parameter | Presence/default | Contract |
|---|---|---|
| `base` | Required | inline surface, editable detail generator or declared opaque material dependency |
| `fields` | Optional; `{}` | named scalar DAG, up to 32 entries |
| `layers` | Optional; `[]` | up to 16 masked partial surfaces or material dependencies |
| `size` | Optional; `512` | 64..2048 square pixels |
| `tile_m` | Required | 0.01..100 metres per repeat |
| `seed` | Optional; `0` | uint32 |
| `outputs` | Optional; `["basecolor","orm","normal","height"]` | unique role list containing basecolor and orm |
| `save_masks` | Optional; `false` | optional boolean |
| `alpha_mode` | Optional; `OPAQUE` | OPAQUE, MASK or BLEND |
| `alpha_cutoff` | Optional; `0.5` | 0..1 for MASK |

### Conditional requirements

- Declare every base/layer material in depends. Local scalar image requires license. Imported dependency must have physical height or explicit missing_height: flat.
- Use surface.opacity and alpha_mode MASK or BLEND together. alpha_cutoff applies to MASK only.

## Nested authoring operations

### `shared`

{kind:shared,file:relative field.json,license,axes:[row,column,(slice)],origin:[coordinates],span:[row_extent,column_extent],range:[low,high],boundary?:nearest/grid-wrap/constant}; reads verified scalar Field bundle; Python API may use name and shared_fields instead of file. Texture samples use pixel centers; third axis remains fixed.

**Practice:** Share a single scalar field across geometry, VFX and material sampling. Explicitly map named coordinates and units; choose boundary and value range before using it as a mask. Do not assume arbitrary shared fields tile seamlessly.

### `fields`

Object of 0..32 named scalar DAG nodes; references may be forward, no cycles; values clamp to [0,1]; max 32 Mi scalar samples. Deterministic field seed derived from master seed and field name unless explicit.

**Practice:** Build a small named acyclic scalar DAG, use fixed seed for comparisons and keep physical frequencies resolvable. Inspect masks before adding layers.

### `noise`

{kind:noise,scale_m:positive metres or [x,y],seed?:uint32}; periodic value lattice with cubic smooth interpolation; whole tile cells, at least four texels/cell and at most 256 cells/axis. Effective scale reported.

**Practice:** For surfaces select scale/lattice and anisotropy relative to texels; for audio set spectral band/slope relative to intended friction or ambience. Neither is measured material response.

### `cells`

{kind:cells,scale_m:metres,seed?:uint32,output?:distance/edge/value,jitter?:0..1 default .9}; isotropic >=2 cells/axis, approximate edge F2-F1 in cell units, not SDF.

**Practice:** Choose scale based on desired cell diameter and resolution; use borders for cracks and interiors for variation. Avoid interpreting procedural cells as physical fracture simulation.

### `bands`

{kind:bands,cycles:[signed integer U,V],phase?:cycles,warp?:field,warp_cycles?:-16..16}; integer cycles per repeat, each abs <=min(256,size//4), nonzero vector, warp and warp_cycles together.

**Practice:** Use integer periodic cycles for directional marks; warp slowly with a named field, not high-frequency distortion that aliases. Compare repeats and resolution.

### `constant`

{kind:constant,value:0..1}

**Practice:** Use constant for uniform masks or deliberate baselines; no reason to spend memory on complex noise for a uniform property.

### `remap`

{kind:remap,field,input:[lo,hi] strictly increasing in 0..1,output?:[0..1,0..1] default [0,1],curve?:smooth/linear}

**Practice:** Use monotone threshold/contrast intentionally; inspect clipped ranges and narrow transitions. Don't use hard threshold below available texture resolution.

### `invert`

{kind:invert,field}

**Practice:** Invert a mask only when its semantic meaning is reversed; verify black/white coverage and avoid accidentally inverting color or normal channels.

### `combine`

{kind:combine,a:field,b:field,op:add/subtract/multiply/min/max/mix,weight?:0..1 or field for mix only}

**Practice:** Build simple scalar masks from named fields using explicit arithmetic, then inspect clamping and contrast. Avoid redundant nodes and flattening meaningful variation.

### `image`

{kind:image,file,license}; square 8/16-bit grayscale local image; source hash recorded, periodicity not guaranteed.

**Practice:** Use licensed scalar source with correct bit depth and semantic range. Do not assume input edge continuity; review repeats and resizing.

### `base`

Choose one of {detail:{style,color?,wear?,cells?,relief_mm?}}, {surface:{color,roughness?,metallic?,ao?,height_mm?,emission?,opacity?}}, or {material:dependency,missing_height?:require/flat}. Detail inherits size, tile_m (.05..20 m) and seed. Inline surface defaults roughness .65, metallic 0, AO 1, height 0.

**Practice:** Start with the intended substrate or primary solid before adding operations. Keep its coordinate frame/physical tile scale consistent with every dependent layer or tool.

### `surface`

color and emission: sRGB [R,G,B] or {field,low:[R,G,B],high:[R,G,B]} with linear interpolation. Other channels: number or {field,range:[lo,hi]} in [0,1] except height_mm [-100,100] per input. Reversed ranges allowed. Surface opacity controls coverage and defaults to 1. Layer opacity controls blend weight.

**Practice:** Assign channels by physical semantics: base color, roughness, metallic, AO, physical height. Change only needed channels and inspect mixed values under realistic lighting.

### `layers`

0..16 {surface:partial channel object OR material:dependency,missing_height?:require/flat,mask:field or 0..1,opacity?:0..1 default 1,height_mode?:replace/add default replace}; missing inline channels unchanged. Additive height adds weighted physical millimetres. Layer order matters.

**Practice:** Order layers deliberately: material and VFX bottom-to-top, animation in declared blend order, audio by timing. Review independent components before mixing; avoid stacking redundant detail.

### `dependencies`

Declared opaque square physically scaled materials. Output tile_m/source tile_m integer 1..16 and pixel size divisible by repeat with >=16 pixels/repeat. Missing height must be explicitly flat; independent forward-facing tangent normal details are retained as slope residuals.

**Practice:** Declare material IDs explicitly and verify source tile compatibility. Don't assume color, normal and height from an unrelated material are interchangeable.

### `outputs`

Unique role list with basecolor and orm; optional normal,height,roughness,metallic,ao,emission. Emission auto-exports when authored and outputs is omitted, and requires the role when outputs is explicit. Physical uint16 height uses min_m/max_m. save_masks adds effective layer masks.

**Practice:** Request mandatory basecolor/ORM plus only useful roles; omission is deliberate loss. Preserve originals and verify actual roles, dimensions and ORM channels.


### `blocks`

{kind:blocks,scale_m,output?:face/variation,seed?,joint_m?,feather_m?,stagger?,variation?}; periodic rows, even Y count for stagger, known gap and transition width. A shared explicit seed aligns outputs.

**Practice:** Author joints and stagger with metric widths. Share a seed across face and block variation to keep colors aligned with structure.

### `weave`

{kind:weave,scale_m,fill?:.15.. .98,output?:relief/coverage/warp}; plain weave with alternating crossings, even X and Y counts, at least two texels per strand.

**Practice:** Assign separate height and warp masks to keep visible crossings and fiber dyes under independent control. Review at both near and far scale.

### `marks`

{kind:marks,length_m,width_m,count?:1..512,seed?,angle?,spread?,variation?,softness?}; seeded elliptical footprints, periodic wrap. Width after variation must span at least two texels. Angle is in degrees from +U toward increasing image row.

**Practice:** Use a narrow ellipse for scratches and near-equal dimensions for pores. Multiply by a coarse region mask for local wear or pore clusters.

## Choosing specific operations

**`blocks.face`:** Use face coverage to blend joint and body materials with a single mask. Review joint widths at the target resolution.

**`blocks.variation`:** Share scale, stagger, variation and seed with face, then feed stable per-block values to shade and roughness independently.

**`weave.relief`:** Map alternating thread heights to physically plausible millimetres and inspect grazing highlights.

**`marks`:** Orient and size marks in the tile frame. Blend pits into height and roughness without tying every channel to the same mask.

**`cells.distance`:** Use cell distance for varied rounded interiors. Inspect spatial scale and avoid confusing distance field with physical relief.

**`cells.edge`:** Use approximate cell borders for crack or grout masks; remap width at available resolution; not a true signed distance function.

**`cells.value`:** Use stable per-cell variation for roughness/color; don't force height discontinuities unless desired.

**`combine.add`:** Use additive masks/details with awareness of clamping; check saturated areas.

**`combine.subtract`:** Remove a field from another to isolate residual or defects; inspect clipped negative values.

**`combine.multiply`:** Gate one field with another; useful for localizing fine structure to broad mask; verify coverage.

**`combine.min`:** Use smaller of fields for intersection-like soft mask; compare intended edge shape.

**`combine.max`:** Use larger of fields for union-like coverage; avoid erasing useful contrast.

**`combine.mix`:** Interpolate between fields with constant or field weight; inspect endpoints and mask scale.

**`height_mode.replace`:** Blend physical height endpoints with mask and opacity; use where layer replaces substrate profile.

**`height_mode.add`:** Add weighted relief in millimetres without replacing lower height; avoid excessive summed displacement and inspect normals.

**`missing_height.flat`:** Explicitly accept missing physical height as flat; independent source normal detail is not retained. Read warning and decide whether acceptable.


## Reproducible starting point

Use bundled manifest and selected ID; embedded manifest is its transitive dependency closure.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "surface_demo",
      "kind": "material.compose",
      "params": {
        "tile_m": 0.32,
        "size": 128,
        "seed": 3,
        "fields": {
          "macro": {
            "kind": "noise",
            "scale_m": 0.08
          },
          "fine": {
            "kind": "noise",
            "scale_m": 0.02
          },
          "wear": {
            "kind": "remap",
            "field": "macro",
            "input": [
              0.64,
              0.94
            ]
          }
        },
        "base": {
          "surface": {
            "color": {
              "field": "macro",
              "low": [
                0.13,
                0.26,
                0.34
              ],
              "high": [
                0.25,
                0.45,
                0.52
              ]
            },
            "roughness": 0.32,
            "metallic": 0,
            "height_mm": {
              "field": "fine",
              "range": [
                -0.08,
                0.08
              ]
            }
          }
        },
        "layers": [
          {
            "mask": "wear",
            "surface": {
              "color": [
                0.5,
                0.51,
                0.48
              ],
              "metallic": 0.9,
              "roughness": 0.4,
              "height_mm": -0.12
            }
          }
        ],
        "outputs": [
          "basecolor",
          "orm",
          "normal",
          "height",
          "roughness",
          "metallic",
          "ao"
        ]
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/material_catalog.json --ids surface_demo --out output/surface_demo --quality-report
```

**Review:** Inspect actual CPU shaded sphere and 2x2 tile, map contact sheet, effective field scales and coverage, physical relief and target rendering. CPU preview has no IBL or displacement. Technical audit is not artistic approval.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
