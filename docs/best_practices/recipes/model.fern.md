# model.fern — Best practices

Arching fronds with paired geometric leaflets.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/nature.py)

## Decision and authoring strategy

**Use when:** Quick stylized fern-like leaf arrangement.

**Limitations:** Avoid for species-accurate shape or a custom arbitrary leaf architecture.

**Parameter strategy:** Adjust spread/height and fronds/leaflets separately; vary foliage palette through material choices and seed.

**Acceptance checks:** Inspect leaf silhouette, side views, double-sided appearance and LOD coverage.

**Alternatives and composition:** model.organic for custom ribbons and material variants; licensed foliage asset.

## Actual interface

**Outputs:** GLB and optional LODs

**Limits:** Stylized geometry, no wind simulation.

| Parameter | Presence/default | Contract |
|---|---|---|
| `height` | Optional; `0.65` | m (direct bound: number 0.15–3) |
| `spread` | Optional; `1` | m (direct bound: number 0.2–5) |
| `fronds` | Optional; `10` | 4..24 (direct bound: integer 4–24) |
| `leaflets` | Optional; `10` | 4..20 pairs (direct bound: integer 4–20) |
| `seed` | Optional; `0` | uint32 |
| `lod_count` | Optional; `1` | 0..2 (direct bound: integer 0–2) |
| `foliage` | Optional; `{"name":"foliage","color":[0.11,0.29,0.055,1],"roughness":0.85}` | material |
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
      "id": "fern",
      "kind": "model.fern",
      "params": {
        "height": 0.72,
        "spread": 1.35,
        "fronds": 14,
        "leaflets": 14,
        "seed": 3,
        "lod_count": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/organic.json --ids fern --out output/model_fern
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
