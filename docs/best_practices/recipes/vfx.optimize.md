# vfx.optimize

Repack synchronized VFX passes, with optional per-tile role-aware resizing.

## Purpose

Reduce VFX texture footprint or change the atlas grid while retaining indexed frame timing and compatible roles.

## Outputs

Repacked PNG roles and shared frame rectangles with tile checksums, regenerated UVs, native audit metrics and per-role before/after bytes and decoded linear error estimates.

## Limitations

Layered AMT square-tile atlases with a role contract. Resizing is lossy; RGB emission and RGBA passes are filtered independently. No animation retiming, frame deletion, or target texture compression.

| Parameter | Presence | Contract |
|---|---|---|
| `asset` | Required | Declared layered VFX or particle atlas |
| `max_tile_size` | Optional | 16..512, default source edge, no upscaling |
| `columns` | Optional | 1..32, default source grid |
| `padding` | Optional | 1..16 pixels, default source gutter |

Use for a derived smaller VFX atlas or an explicit atlas grid change with the same timing.

Use the original if detail loss is unacceptable or the atlas lacks a role contract.

Specify the smallest acceptable tile edge and a grid with gutters appropriate to the target sampling.

Compare on actual playback, verify the decoded pixel deltas, the seam and original map roles.

Use the authored original or engine texture compression when repacking is unnecessary.

Resize RGBA in premultiplied linear light and emission independently in linear light. Verify every synchronized role.

## Reproducible starting point

```json
{
  "schema": 1,
  "assets": [
    {
      "id": "veil_loop",
      "kind": "vfx.compose",
      "params": {
        "size": 176,
        "frames": 36,
        "columns": 8,
        "fps": 20,
        "seed": 851,
        "playback": "periodic",
        "emission": true,
        "separate": true,
        "layers": [
          {
            "type": "planar",
            "shape": "filament",
            "scale": [
              1,
              1
            ],
            "warp": 0,
            "color": [
              0.22,
              0.21,
              0.76
            ],
            "hot_color": [
              0.53,
              0.59,
              0.97
            ],
            "opacity": 0.32,
            "filament": {
              "paths": [
                [
                  [
                    -0.68,
                    0.18
                  ],
                  [
                    -0.56,
                    -0.03
                  ],
                  [
                    -0.21,
                    -0.19
                  ],
                  [
                    0.24,
                    -0.18
                  ],
                  [
                    0.55,
                    -0.37
                  ],
                  [
                    0.61,
                    -0.58
                  ]
                ],
                [
                  [
                    -0.65,
                    0.32
                  ],
                  [
                    -0.28,
                    0.15
                  ],
                  [
                    0.19,
                    0.13
                  ],
                  [
                    0.43,
                    0.04
                  ],
                  [
                    0.61,
                    -0.14
                  ],
                  [
                    0.73,
                    -0.37
                  ]
                ]
              ],
              "width": 0.043,
              "halo": 0.1,
              "cycles": 1,
              "flutter": 0.12
            },
            "emission": 0.45,
            "emission_profile": "edge",
            "end_center": [
              -0.035,
              0.045
            ]
          },
          {
            "type": "planar",
            "shape": "filament",
            "scale": [
              1,
              1
            ],
            "warp": 0,
            "color": [
              0.13,
              0.53,
              0.74
            ],
            "hot_color": [
              0.51,
              0.91,
              1
            ],
            "opacity": 0.46,
            "filament": {
              "paths": [
                [
                  [
                    -0.69,
                    0.51
                  ],
                  [
                    -0.57,
                    0.23
                  ],
                  [
                    -0.26,
                    -0.12
                  ],
                  [
                    0.18,
                    -0.34
                  ],
                  [
                    0.56,
                    -0.39
                  ],
                  [
                    0.76,
                    -0.3
                  ]
                ],
                [
                  [
                    -0.6,
                    0.57
                  ],
                  [
                    -0.6,
                    0.33
                  ],
                  [
                    -0.37,
                    0.05
                  ],
                  [
                    0.02,
                    -0.16
                  ],
                  [
                    0.52,
                    -0.3
                  ],
                  [
                    0.68,
                    -0.46
                  ]
                ],
                [
                  [
                    -0.72,
                    0.37
                  ],
                  [
                    -0.45,
                    0.15
                  ],
                  [
                    -0.12,
                    0.06
                  ],
                  [
                    0.3,
                    -0.13
                  ],
                  [
                    0.59,
                    -0.41
                  ],
                  [
                    0.58,
                    -0.58
                  ]
                ]
              ],
              "width": 0.019,
              "halo": 0.08,
              "cycles": 1,
              "flutter": 0.085
            },
            "emission": 0.77,
            "emission_profile": "core",
            "end_center": [
              0.025,
              -0.03
            ]
          },
          {
            "type": "planar",
            "shape": "filament",
            "scale": [
              1,
              1
            ],
            "warp": 0,
            "color": [
              0.41,
              0.3,
              0.71
            ],
            "hot_color": [
              0.79,
              0.67,
              1
            ],
            "opacity": 0.35,
            "filament": {
              "paths": [
                [
                  [
                    -0.56,
                    0.45
                  ],
                  [
                    -0.14,
                    0.33
                  ],
                  [
                    0.22,
                    0.14
                  ],
                  [
                    0.52,
                    -0.08
                  ],
                  [
                    0.66,
                    -0.28
                  ]
                ]
              ],
              "width": 0.02,
              "halo": 0.065,
              "cycles": 2,
              "flutter": 0.07
            },
            "emission": 0.43,
            "envelope": [
              [
                0,
                0.7
              ],
              [
                0.42,
                1
              ],
              [
                1,
                0.7
              ]
            ]
          }
        ]
      }
    },
    {
      "id": "veil_compact",
      "kind": "vfx.optimize",
      "depends": [
        "veil_loop"
      ],
      "params": {
        "asset": "veil_loop",
        "max_tile_size": 112,
        "columns": 6,
        "padding": 3
      }
    }
  ]
}
```

```sh
python -m amt deliver examples/vfx_appearance.json --ids veil_compact --out output/veil_compact --quality-report
```
