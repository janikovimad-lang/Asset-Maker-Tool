# vfx.prepare — Best practices

Prepare external RGBA frames with linear-light alpha-aware resampling and loop diagnostics.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../VFX.md) · [source](../../../amt/vfx_import.py)

## Decision and authoring strategy

**Use when:** Pack supplied licensed RGBA frames with edge bleed.

**Limitations:** Avoid re-generating already good source animation or treating padding as extra image area.

**Parameter strategy:** Check source ordering, fps, size, bleed and loop flag; keep original frames for revision.

**Acceptance checks:** Compare playback to original, alpha fringe, rects and loop seam.

**Alternatives and composition:** vfx.flipbook for simple packing/synthesis; external renderer for missing source footage.

## Actual interface

**Outputs:** RGBA atlas and playback metadata

**Limits:** Numerical continuity is not visual loop approval.

| Parameter | Presence/default | Contract |
|---|---|---|
| `sources` | Required | 2..64 local RGBA images |
| `license` | Required | required |
| `size` | Optional; `256` | 32..512 (direct bound: integer 32–512) |
| `columns` | Optional; `6` | 1..32 (direct bound: integer 1–32) |
| `padding` | Optional; `4` | 1..16 (direct bound: integer 1–16) |
| `fps` | Optional; `24` | 1..120 (direct bound: number 1–120) |
| `loop` | Optional; `false` | boolean |
| `bleed` | Optional; `8` | 0..32 (direct bound: integer 0–32) |

### Conditional requirements

- All frames must be equal-sized alpha-bearing images; license required.

## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "authored_frames",
      "kind": "vfx.prepare",
      "params": {
        "sources": [
          "frame_00.png",
          "frame_01.png",
          "frame_02.png",
          "frame_03.png",
          "frame_04.png",
          "frame_05.png",
          "frame_06.png",
          "frame_07.png",
          "frame_08.png",
          "frame_09.png",
          "frame_10.png",
          "frame_11.png"
        ],
        "license": "AMT original synthetic fixture, CC0-1.0",
        "size": 192,
        "columns": 4,
        "loop": true,
        "fps": 12
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python examples/vfx_fixture.py examples
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/vfx_extra.json --ids authored_frames --out output/vfx_prepare
```

**Review:** vfx-preview for flipbooks; inspect/render for mesh; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
