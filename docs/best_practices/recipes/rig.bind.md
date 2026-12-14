# rig.bind — Best practices

Create explicit skeleton and rigid or proximity skin weights from a static GLB.

**Role:** Source-driven / processing. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../RIGGING.md) · [source](../../../amt/rigging.py)

## Decision and authoring strategy

**Use when:** Bind flat translation-only static GLB to an explicit skeleton.

**Limitations:** Avoid with rotated hierarchy, existing skin or anatomical weight requirements.

**Parameter strategy:** Provide parent-first world joints; complete rigid mapping for hard parts; tune blend_radius cautiously for smooth mode.

**Acceptance checks:** Compare rest shape and bends; examine normalized influences and seams.

**Alternatives and composition:** rig.hierarchy for oriented hierarchy; external rigging for anatomy.

## Actual interface

**Outputs:** Skinned GLB

**Limits:** Not anatomical auto-rig, no existing skin rebinding.

| Parameter | Presence/default | Contract |
|---|---|---|
| `source` | Optional; conditional as applicable | local GLB; mutually exclusive with asset |
| `asset` | Optional; conditional as applicable | declared GLB dependency; mutually exclusive with source |
| `license` | Optional; conditional as applicable | required for local source |
| `credit` | Optional; `""` | optional local attribution |
| `joints` | Required | 1..128 objects {name,position,parent?}; one root, parent before child, world positions XYZ metres. |
| `mode` | Required | rigid/smooth |
| `mapping` | Optional; conditional as applicable | mesh node to joint |
| `blend_radius` | Optional; `0.1` | metres |

### Conditional requirements

- Exactly one of source or asset. Local source requires license; dependency uses depends and inherits provenance (omit license/credit).
- Rigid mode requires full mapping of mesh nodes to joints; smooth uses proximity weights.

## Nested authoring operations

### `joints`

Ordered {name,position:[x,y,z],parent?:name}; root parent omitted/null. All rest positions world space.

**Practice:** Use parent-first exact names and world rest positions; for hierarchy use absolute orientation. Check rest-pose invariance and influence assignments before animating.

### `mapping`

Rigid mode object mesh node name -> joint name; complete mapping. Smooth mode uses proximity, not anatomical weights.

**Practice:** Map unique exact source names to intended target nodes; for rigid skin include all required mesh nodes. Validate left/right and rest orientation; no name-based anatomical inference.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "hose",
      "kind": "rig.bind",
      "params": {
        "source": "hose.glb",
        "license": "original synthetic AMT fixture",
        "mode": "smooth",
        "blend_radius": 0.22,
        "joints": [
          {
            "name": "base",
            "position": [
              0,
              0,
              0
            ]
          },
          {
            "name": "mid",
            "parent": "base",
            "position": [
              0,
              0.7,
              0
            ]
          },
          {
            "name": "tip",
            "parent": "mid",
            "position": [
              0,
              1.4,
              0
            ]
          }
        ]
      }
    }
  ]
}
```

Setup (only if needed):
```sh
python -m examples.animation_fixture examples/hose.glb
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/animation_smooth.json --ids hose --out output/rig_bind
```

**Review:** character-inspect and animation-inspect for clips; visual deformation review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
