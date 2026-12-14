# Deformation, fracture and volume editing

Search for fracture, collapse or volume. Use `python -m examples.destruction` to see the operations together.

## Choose a representation

- Use fracture.influence and deform for local shape changes that preserve connectivity. Accumulate repeated damage before changing topology.
- Use split for a cut or partition for a group of pieces. Keep cut identifiers and material slots. Use fracture.transfer when cutting in rest space and carrying deformation onto fragments.
- Use bonds and Support for connectivity, loads and loss of support. Use Volume.edit or stamp when removing or adding material locally.

## Meshes and events

Wrap a closed mesh with piece(mesh, slots). Inspect measure(density) for mass properties. Use part.region() or region(cut) to restrict particle emission to relevant faces. Preserve the mapping from cut IDs to material attributes. Use spec() to pass geometry onward.

Construct Support(centers, links, anchors) from pieces and bonds(parts, strength). Apply load and inspect groups() after each change. Keep unsupported groups separate from anchored groups. Send resulting events to an EventStream for synchronized dust, audio and surface changes.

## Editable volumes

```python
import numpy as np
from amt.volume import Volume

base = lambda xyz: np.linalg.norm(xyz, axis=1) - 2
v = Volume(base, step=0.04, cells=16, material=lambda p: (p[:,1] < 1.8).astype(int))
events = v.edit([[0,2,0],[0,1.6,0]], 0.18, mode="carve", time=0.2, normal=[0,1,0])
updates = {key: v.mesh(key) for key in v.pop_dirty()}
```

Define the base with a scalar, Field or callable. edit sweeps a sphere along points. stamp accepts a shape and bounds. Use carve for removal, fill for addition, damage for accumulated changes and erode for surface loss. Keep material and cut IDs stable across edits.

Consume pop_dirty() once per update and regenerate mesh(key) only for affected chunks. Use field(key, channel, halo) to include neighbour samples for derived data. When saving edits with v.save(path), retain the base and material functions for Volume.restore(path, base, material). Check seams, openings and interior faces after overlapping edits.
