# vfx.flipbook — Best practices

Authored RGBA frame atlas or designed smoke/fire/spark/ring one-shot; no particle runtime.

**Role:** Compatibility / simple fallback. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/images.py)

## Decision and authoring strategy

**Use when:** Import authored RGBA sequence or quickly create a simple effect.

**Limitations:** Do not treat preset smoke/fire as calibrated fluid or assume a generated sequence loops.

**Parameter strategy:** Use source frames when available; set fps and padding from playback/filtering needs; preserve chronological order; use loop only for verified loops.

**Acceptance checks:** Review animation on black and white, first/last frame and frame rects; test engine blend and mips.

**Alternatives and composition:** vfx.prepare for cleaned source atlas; vfx.compose for layered one-shot; vfx.volume for gas.

## Actual interface

**Outputs:** RGBA atlas and frame rectangles

**Limits:** Basic resampling and stylized effects; generated sequences are one-shot.

| Parameter | Presence/default | Contract |
|---|---|---|
| `kind` | Optional; `"smoke"` | smoke/fire/spark/ring |
| `size` | Optional; `128` | 16..512 (direct bound: integer 16–512) |
| `frames` | Optional; `16` | 2..128 (direct bound: integer 2–128) |
| `columns` | Optional; `4` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `2` | 1..16 (direct bound: integer 1–16) |
| `fps` | Optional; `20` | 1..120 (direct bound: number 1–120) |
| `seed` | Optional; `0` | integer |
| `sources` | Optional; conditional as applicable | optional local images |
| `license` | Optional; conditional as applicable | required for sources |
| `loop` | Optional; `false` | authored only |

### Conditional requirements

- If sources supplied, license required; otherwise kind defaults to smoke. Use generated effects as one-shot.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "spark",
      "kind": "vfx.flipbook",
      "params": {
        "kind": "spark",
        "frames": 12,
        "size": 64
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids spark --out output/vfx_flipbook
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
