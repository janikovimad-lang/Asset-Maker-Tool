# model.assembly — Best practices

Build multi-part GLB from parametric meshes with optional translation clips.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../API.md) · [source](../../../amt/models.py)

## Decision and authoring strategy

**Use when:** Small straightforward primitive assemblies with optional simple translation clips.

**Limitations:** Avoid for oriented attachment chains, repeated geometry reuse or elaborate joints.

**Parameter strategy:** Name each part uniquely; author positions before choosing origin; put material IDs in depends; treat sockets as authoring coordinates.

**Acceptance checks:** Verify shifted bounds, socket positions and translated clip endpoints; collider suggestion is not collision geometry.

**Alternatives and composition:** model.compose for hierarchy/repeats; rig.hierarchy plus animation.author for articulation.

## Actual interface

**Outputs:** GLB, bounds, sockets and optional translation clips

**Limits:** Only simple authored translation clips; not general assembly constraints, CAD or physics.

| Parameter | Presence/default | Contract |
|---|---|---|
| `parts` | Required | 1..256 uniquely named part objects; shape-specific geometry, optional transforms and material. See nested_contracts. |
| `origin` | Optional; `"ground"` | ground/center/authored |
| `sockets` | Optional; `{}` | Object of unique socket names to XYZ positions in authored local metres, shifted by origin on export. |
| `collider` | Optional; `"box"` | box/none |
| `animations` | Optional; `[]` | list: name, part, times, offsets |

### Conditional requirements

- Each part has shape-specific fields; use version guide/API for nested schema.

## Nested authoring operations

### `material`

Preset wood/steel/paint/rubber, declared material asset ID, or inline object with name, linear RGBA color, roughness, metallic (0..1). Declare every material asset in depends. Preset names are reserved.

**Practice:** Use independent material slots when physical components differ; use linear inline GLB factors vs sRGB authored texture colors. Declare dependencies and verify actual target tangents.

### `parts`

```json
{
  "required": [
    "name",
    "shape"
  ],
  "common_optional": {
    "position": "XYZ metres default [0,0,0]",
    "rotation": "XYZ degrees default [0,0,0]",
    "material": "material specification default steel",
    "segments": "default 2 for box, otherwise 48"
  },
  "shapes": {
    "box": {
      "required": [
        "size"
      ],
      "optional": [
        "bevel",
        "uv_tile_m"
      ]
    },
    "cylinder": {
      "required": [
        "radius",
        "height"
      ]
    },
    "lathe": {
      "required": [
        "profile"
      ],
      "profile": "closed [radius,y] metre cross-section"
    },
    "pipe": {
      "required": [
        "points",
        "radius",
        "wall",
        "bend_radius"
      ]
    }
  },
  "rules": "Unique names; shape-specific dimensions required. Box bevel in metres; uv_tile_m controls metric repeat."
}
```


**Practice:** Design a small representative component first, then expand hierarchy or repetition. Verify naming, attachment and geometry budget; don't assume all overlaps are intended.

### `animations`

```json
{
  "required": [
    "name",
    "part",
    "times",
    "offsets"
  ],
  "times": "increasing seconds",
  "offsets": "XYZ metre offsets relative to part translation"
}
```


**Practice:** Keep simple translation clips for independent moving parts; verify origin shifts and key endpoints; use full animation recipes for rotations or constraints.


## Reproducible starting point

Use the bundled manifest and selected ID; the embedded manifest is its transitive dependency closure. Keep relative paths relative to the manifest folder.

The following is the existing catalog example, not a required style. Replace synthetic fixture attribution with your real source license. Use the actual source tree/fixture paths; do not assume files embedded in JSON exist.

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "mechanism",
      "kind": "model.assembly",
      "params": {
        "parts": [
          {
            "name": "base",
            "shape": "box",
            "size": [
              0.5,
              0.12,
              0.5
            ],
            "position": [
              0,
              0.06,
              0
            ],
            "bevel": 0.01,
            "material": "paint"
          },
          {
            "name": "rod",
            "shape": "cylinder",
            "radius": 0.06,
            "height": 0.6,
            "position": [
              0,
              0.42,
              0
            ]
          }
        ],
        "animations": [
          {
            "name": "stroke",
            "part": "rod",
            "times": [
              0,
              0.8,
              1.6
            ],
            "offsets": [
              [
                0,
                0,
                0
              ],
              [
                0,
                0.15,
                0
              ],
              [
                0,
                0,
                0
              ]
            ]
          }
        ],
        "collider": "none"
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/workshop.json --ids mechanism --out output/model_assembly
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
