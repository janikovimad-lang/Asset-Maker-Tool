# character.robot — Best practices

Static angular service robot with named armor parts, optics and joint sockets.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../CHARACTERS.md) · [source](../../../amt/robot_assets.py)

## Decision and authoring strategy

**Use when:** Quick modular mechanical static body and landmarks.

**Limitations:** Not general humanoid generation or an animated rig.

**Parameter strategy:** Set height and separate armor/joint/trim/lens materials; preserve names if using rig.robot.

**Acceptance checks:** Review joint positions, actual proportions and component intersections.

**Alternatives and composition:** model.compose plus rig.hierarchy for arbitrary mechanical character.

## Actual interface

**Outputs:** GLB and sockets

**Limits:** Stylized static robot, no skin/animation unless further processed.

| Parameter | Presence/default | Contract |
|---|---|---|
| `height` | Optional; `1.8` | nominal metres (direct bound: number 0.4–4) |
| `armor` | Optional; `{"name":"armor","color":[0.2,0.31,0.36,1],"metallic":0.58,"roughness":0.36}` | material |
| `joint` | Optional; `{"name":"joint","color":[0.045,0.055,0.06,1],"metallic":0.4,"roughness":0.55}` | material |
| `trim` | Optional; `{"name":"trim","color":[0.72,0.34,0.06,1],"metallic":0.35,"roughness":0.45}` | material |
| `lens` | Optional; `{"name":"lens","color":[0.09,0.55,0.72,1],"metallic":0.25,"roughness":0.19}` | material |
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
      "id": "robot",
      "kind": "character.robot",
      "params": {}
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids robot --out output/character_robot
```

**Review:** character-inspect; visual pose review; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
