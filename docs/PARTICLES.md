# Particles, time, materials and sound

See [collision geometry](GEOMETRY.md) for radii and repeated impacts. Each operation can run independently.

## Discover operations

```sh
python -m amt particles tools --compact
python -m amt events tools --compact
python -m amt particles help emit
python -m amt events help EventStream.cluster
python -m amt find "particles to audio"
python -m amt describe amt.reactions.imprint --brief
```

Use find for ranked suggestions and describe for a specific contract.

## One contact, three outputs

```python
import numpy as np
from amt import particles as pt, reactions as rx, foley, atelier, patina
from amt.events import Curve, Event, EventStream, Timeline
from amt.geometry import box

plate = box([1, .10, 1]).moved([0, -.05, 0])
face = atelier.select(plate, normal=[0, 1, 0])
p = pt.emit([0, .252, 0], speed=.6, direction=[0, -1, 0])
frames, events = pt.simulate(p, 1, target=face, response="deposit")
hits = events.filter("contact")
print(hits[0]["time"], hits[0]["intensity"])

# Use the trajectory as the single source of position and time.
sound = foley.contact("wood", "ceramic", duration=.5)
audio = rx.audio_from_events(hits, sound, 1)
texels = patina.bake(atelier.split(face), 64)
mask = rx.imprint(hits, texels, .12)
paint = patina.paint(patina.finish(64, [.18,.21,.23]), mask,
                     color=[.61,.38,.07], roughness=.23)
children = pt.emit(hits, count=12, speed=.8, spread=60,
                   direction="normal", lifetime=.4, seed=7)
second, secondary = pt.simulate(children, 1, acceleration=[0,-6,0])
```

Audio uses 48 kHz float samples. Use seconds for time, XYZ metres for positions and a consistent frame for velocities and surface normals. Derive sound, secondary particles and material marks from the same contacts.

## Event timing

Event carries time, kind and optional spatial data. EventStream copies event records. Filter by kind, predicate or half-open interval. Cluster related events when many contacts fall inside one perceptual window. Preserve representative positions, time and strength. Use curves to drive changes over time.

## Particle channels

```python
rate = Curve([[0,0],[.2,60],[1,0]])
born = pt.schedule(1, rate=rate, bursts=[(.1,6)], jitter=.002, seed=4)
cloud = pt.emit(face, len(born), birth=born, speed=.7, direction="normal",
                lifetime=.5, spread=35, seed=9, moisture=.6)
fade = Curve([[0,0],[.1,1],[1,0]])
def motion(q):
    return pt.force(q, "curl", strength=.3, scale=.18) + pt.force(q, "drag", .5)
snapshots, changes = pt.simulate(cloud, 1, fps=30, acceleration=motion,
                                bindings=[("life","opacity",fade)])
```

ParticleSet stores position and velocity with aligned per-particle attributes. Keep channel lengths consistent when filtering or combining populations. Map source channels through curves and schedule bursts against a shared clock.

Emit from a point, a polyline or a selected surface. Triangle sampling accounts for area. Keep emission directions in the surface frame. Advance in steps small enough for the collision geometry. Use contact position for marks and particle centre for subsequent motion.

Use reactions to turn an event stream into a bounded number of secondary emissions, sound layers or surface edits. Explicitly limit recursive effects. Keep visual sprite size separate from collision radius. Record only the frames needed for playback. For portable forces and live evaluation see [field delivery](ASSEMBLY-BRIDGE.md).

## Review

```sh
python -m examples.reactions output/reactions
```

The example combines impacts, secondary particles, sound and material maps. Inspect contact timing and apparent scale before increasing the population. For large effects compare the memory cost of recorded frames with live simulation.
