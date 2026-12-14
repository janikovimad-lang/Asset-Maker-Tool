# material.procedural — Best practices

Stylized tileable grain, brushed metal or wood-like surface.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/materials.py)

## Decision and authoring strategy

**Use when:** Quick inexpensive grain, brushed or wood-like background surface.

**Limitations:** Avoid as a hero-quality scan substitute or when physical repeat scale is required.

**Parameter strategy:** Pick pattern first, then color, roughness and metallic; keep seed fixed while changing strength; increase size only after examining repeat frequency.

**Acceptance checks:** Check tiling, contrast under neutral lighting and whether normals overwhelm the color.

**Alternatives and composition:** material.surface for metric presets; material.compose for independent scale and channels.

## Actual interface

**Outputs:** PNG PBR maps

**Limits:** Simple synthetic patterns, not scanned materials.

| Parameter | Presence/default | Contract |
|---|---|---|
| `size` | Optional; `256` | 16..2048 (direct bound: integer 16–2048) |
| `roughness_variation` | Optional | Roughness amplitude 0..1 (default 0.06) |
| `normal_strength` | Optional | Height-to-normal strength 0..100 (default 4) |
| `seed` | Optional; `0` | integer |
| `color` | Required | sRGB RGB 0..1 (direct bound: vec 0–1) |
| `roughness` | Optional; `0.65` | 0..1 (direct bound: number 0–1) |
| `metallic` | Optional; `0` | 0..1 (direct bound: number 0–1) |
| `pattern` | Optional; `"grain"` | grain/brushed/wood |
| `strength` | Optional; `0.18` | 0..1 (direct bound: number 0–1) |

### Conditional requirements

- No additional top-level condition recorded; recipe-specific validation still applies.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "oak",
      "kind": "material.procedural",
      "params": {
        "color": [
          0.48,
          0.31,
          0.17
        ],
        "pattern": "wood",
        "size": 256,
        "seed": 8
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids oak --out output/material_procedural
```

**Review:** material-preview; inspect repeating texture and final material; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
