# model.fungus — Best practices

Layered stylized mushroom with modeled stalk, cap and optional gills.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/nature.py)

## Decision and authoring strategy

**Use when:** Stylized cap/stem/gill mushroom form.

**Limitations:** Avoid assuming decorative gills reproduce real anatomy or surface continuity.

**Parameter strategy:** Choose height/diameter and style first; assign cap/stem/gills separately, inspect segments at close distance.

**Acceptance checks:** Review underside, gill protrusion, junctions and actual silhouette at each LOD.

**Alternatives and composition:** model.organic integral ridges for controlled continuous surface; external sculpt for realism.

## Actual interface

**Outputs:** GLB and optional LODs

**Limits:** Stylized static geometry.

| Parameter | Presence/default | Contract |
|---|---|---|
| `height` | Optional; `0.22` | m (direct bound: number 0.05–2) |
| `diameter` | Optional; `0.23` | m (direct bound: number 0.05–2) |
| `style` | Optional; `"parasol"` | parasol/bolete |
| `segments` | Optional; `48` | 16..128 (direct bound: integer 16–128) |
| `lod_count` | Optional; `1` | 0..2 (direct bound: integer 0–2) |
| `cap` | Optional; `{"name":"cap","color":[0.46,0.17,0.085,1],"roughness":0.82}` | material |
| `stem` | Optional; `{"name":"stem","color":[0.69,0.55,0.36,1],"roughness":0.85}` | material |
| `gills` | Optional; `{"name":"gills","color":[0.35,0.2,0.12,1],"roughness":0.9}` | material |
| `origin` | Optional; `"ground"` | ground/center/authored |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Nested authoring operations

### `material`

Preset wood/steel/paint/rubber, declared material asset ID, or inline object with name, linear RGBA color, roughness, metallic (0..1). Declare every material asset in depends. Preset names are reserved.

**Practice:** Use independent material slots when physical components differ; use linear inline GLB factors vs sRGB authored texture colors. Declare dependencies and verify actual target tangents.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "parasol",
      "kind": "model.fungus",
      "params": {
        "height": 0.26,
        "diameter": 0.31,
        "segments": 64,
        "lod_count": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/organic.json --ids parasol --out output/model_fungus
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
