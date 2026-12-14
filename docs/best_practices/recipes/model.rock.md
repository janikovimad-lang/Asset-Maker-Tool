# model.rock — Best practices

Seeded irregular rock with static LOD meshes and spherical UVs.

**Role:** Parametric / stylized authoring. **Backends:** core dependencies only.

**Technical reference:** [feature documentation](../../MESH_TOOLS.md) · [source](../../../amt/organic.py)

## Decision and authoring strategy

**Use when:** Procedural static irregular rock with selectable geometric LOD.

**Limitations:** Not scanned geology, fracture or physically accurate destruction.

**Parameter strategy:** Adjust roughness and subdivisions independently; fix seed for comparisons; use faceted only for chosen art style.

**Acceptance checks:** Compare LOD silhouettes at common scale, inspect shading and ground pivot.

**Alternatives and composition:** model.organic or external sculpt/scan for precise shapes; model.optimize for file compaction.

## Actual interface

**Outputs:** GLB and optional LOD GLBs

**Limits:** Procedural stylized rock, not a scan.

| Parameter | Presence/default | Contract |
|---|---|---|
| `size` | Optional; `[1.2,0.7,1]` | XYZ metres (direct bound: vec 0.02–100) |
| `seed` | Optional; `0` | uint32 |
| `roughness` | Optional; `0.48` | 0..0.85 (direct bound: number 0–0.85) |
| `subdivisions` | Optional; `3` | 1..5 (direct bound: integer 1–5) |
| `faceted` | Optional; `false` | bool |
| `lod_count` | Optional; `2` | Number of lower LODs, 0..subdivisions (default 2; supply <= subdivisions). |
| `material` | Optional; `{"name":"stone","color":[0.29,0.27,0.24,1],"roughness":0.9}` | preset or dependency |
| `origin` | Optional; `"ground"` | ground/center/authored |

### Conditional requirements

- lod_count must be <= subdivisions; set it explicitly for subdivisions=1.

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
      "id": "rock",
      "kind": "model.rock",
      "params": {
        "size": [
          1,
          0.8,
          0.65
        ],
        "lod_count": 2
      }
    }
  ]
}
```

Run (choose a fresh output directory):
```sh
python -m amt deliver examples/audit.json --ids rock --out output/model_rock
```

**Review:** inspect GLB; render if Blender available; check bounds/pivot and actual import; run technical audit and inspect actual use in target application. Never infer artistic approval from technical success.

**Decision gate:** If technical constraints pass but the asset does not meet the intended appearance, motion, audio or runtime behavior, revise only the relevant controls or use a better external authoring method. Never ship a diagnostic preview as a production asset unless it was explicitly intended.

[Back to decision guide](../README.md)
