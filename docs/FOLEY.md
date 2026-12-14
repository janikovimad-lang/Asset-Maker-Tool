# Contact and motion sounds

Use local synthesis for quick previews and keep individual layers for editing. Start with a material, action and timing.

```sh
python -m amt audio tools --compact
python -m amt audio help contact
python -m examples.foley output/listening
python -m amt audio batch examples/foley.json --out output/batch
```

Use the preview to compare the contact transient and the resonant tail at a consistent playback level.

## Quick start

```python
from amt import foley as a
s = a.contact("steel", "wood", force=.7, seed=13)
a.export(s, "output/contact.wav")
```

## Editing and recorded sources

```python
from amt import foley as a
from amt.audio_graph import export_stems
from amt.audio_dsp import read_source
from pathlib import Path

can = a.body("steel", form="shell", thickness=.002, size=.8, wear=.35)
floor = a.body("concrete", form="slab", support="fixed")
s = a.interaction(can, floor, action="drop", duration=1.6, seed=3)
s.gain("bounce",-3).decay("source",.65)
x = s.mix()
s.add("grain", a.detail(x,"surface_noise",.07,42)-x)
export_stems("output/layers", s.layers)
a.export(s, "output/drop.wav")
```

contact and its interaction alias return a Sound with named layers, a spec and mix(). Change a layer with gain(name, db), decay(name, seconds), remove(name) or add(name, buffer). Read a local WAV with read_source. Keep track of recording rights.

Balance attack, source and target resonances against friction, surface and secondary events. For a manually timed sequence, disable automatic secondary events where appropriate. detail adds seeded texture to a buffer.

## Bodies and actions

body accepts a material and overrides. body_from_model estimates dimensions from mesh positions or a dimensions/material mapping. Bounds alone cannot determine wall thickness, hollowness or mounting. Listen to the result in context.

Use impact, drop, bounce, scrape, slide, drag, roll, crack, fracture, crush, rattle, creak, tear or flex as appropriate. Set force, angle, duration and seed independently. See [the profile list](ASSEMBLY-BRIDGE.md).

## Variation, fields and timing

```python
from amt import foley as a
s = a.contact("steel","wood",duration=.6)
takes = a.vary(s, count=3, force=(.3,.9), consistency=.8, seed=7)
scene = a.sequence([(0,takes[0]),(.7,takes[1]),(1.4,takes[2])], duration=2)
a.export(scene,"output/sequence.wav")
```

vary generates 1–128 variations. from_field samples a scalar field at specified points and axes. Keep units consistent with the events that drive playback.

## Reference matching

```python
from amt import foley as a
p = a.analyze("output/contact.wav")
s = a.contact("steel", "concrete")
best = a.search(s,p,vary={"size":(.2,1.3),"contact_ms":(.3,4)},trials=32,keep=3)
x = a.match(best[0]["sound"],p,strength=.6,parts=("spectrum","envelope"))
a.export(x,"output/matched.wav")
```

- Analyze a WAV, Sound or 48 kHz array. Stereo is averaged. Save reusable profiles as JSON. Compare 28 spectral bands and 64 envelope segments.
- Match spectrum, envelope or decay with strength in [0,1]. Output is mono and preserves length. Listen for changes to the attack.
- Search evaluates 1–512 candidates including the original. Keep 1–16 finalists within the trial count. Compare body size, damping and contact duration before committing.

## Output

batch writes source, target, action, force and variation combinations into a new directory. Group normalization uses the highest estimated peak and retains relative levels. Individual normalization adjusts each take. export creates a fresh 48 kHz PCM16 WAV. Use export_stems for aligned PCM24 layers. Check the mix for clipping and listen to consecutive variations.
