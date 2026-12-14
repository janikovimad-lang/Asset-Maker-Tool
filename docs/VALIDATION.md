# Review the result

Run `python -m amt verify BUILD` for integrity and `python -m amt audit BUILD` for content checks. Use `python -m amt quality-report BUILD --out REPORT` to prepare review data.

| Output | Check |
|---|---|
| Model | Dimensions, pivot, attachment, seams and normals |
| Material | Scale, tile boundaries and color space per map |
| Sound | Mixed level, peaks and loop transition |
| Motion and effects | Timing, surface contact, first and last frames |
| Bridge | Decoded data and buffer formats in the target application |

[Compare variants](QUALITY.md) · [Read an export](PREFLIGHT.md)
