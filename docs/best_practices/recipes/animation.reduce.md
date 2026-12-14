# animation.reduce — Best practices

Compact GLB and reduce linear TRS keys with explicit local error bounds; preserve STEP changes.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../OPTIMIZATION.md) · [source](../../../amt/asset_optimize.py)

## Decision and authoring strategy

**Use when:** Reduce redundant supported TRS keys against explicit local tolerances.

**Limitations:** Avoid for cubic/morph compression or tight contacts without additional QA.

**Parameter strategy:** Start at zero tolerances, relax translation/scale/rotation separately; choose limits from screen/contact requirements.

**Acceptance checks:** Review sampled world poses and motion contracts; reject if contacts or loop fail even when key count drops.

**Alternatives and composition:** animation.bake or external compression; preserve original if no worthwhile reduction.

## Actual interface

**Outputs:** GLB and optimization.json

**Limits:** Sampled rotation error, not continuous global guarantee; no cubic/morph compression.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `translation_tolerance_m` | Optional; `0` | 0..1, default 0 (direct bound: number 0–1) |
| `scale_tolerance` | Optional; `0` | 0..1, default 0 (direct bound: number 0–1) |
| `rotation_tolerance_deg` | Optional; `0` | 0..10, default 0; sampled angular error (direct bound: number 0–10) |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).
- Only main GLB is output; verify auxiliary assets separately.

## Reproducible starting point

Write manifest beside your actual inputs. Replace placeholder input paths and license with your actual licensed source. Run preflight, then build/deliver.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "example",
      "kind": "animation.reduce",
      "params": {
        "source": "inputs/animated.glb",
        "license": "REPLACE_WITH_SOURCE_LICENSE",
        "rotation_tolerance_deg": 0.1
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver request.json --ids example --out output/animation_reduce
```

**Review:** animation-inspect; compare sampled poses and actual playback; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
