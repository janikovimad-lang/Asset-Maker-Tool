# Analysis and composition

All APIs are optional. See tests/test_extensions.py for executable examples.

- acoustics.timeline accepts mono or two-channel 48 kHz arrays or WAV paths. Each row describes an equal share of the duration with a power-weighted centroid followed by RMS levels in six bands. The analysis uses 2048-sample Hann windows at 480-sample hops. Reference comparisons normalise duration, not gain. Repetition looks for one coherent waveform lag between 120 ms and half the clip. It can miss isolated repeated phrases. A concentrated stable spectrum or repetition is evidence for review, not proof of synthetic origin. Seam metrics compare per-channel samples and slopes with ordinary sample changes.
- lookdev.assembly takes named meshes in one space, directed upper-to-lower joint pairs and camera directions. Counts are visible pixel samples after depth testing. Unseen parts may be intentional internals. Use several views and the intended pixel size.
- fracture.combine sums sampled vector fields. fracture.transfer takes corresponding original and deformed meshes, plus Pieces cut in rest coordinates. Surface vertices use barycentric displacement. Interior vertices use linear tetrahedral interpolation or an explicit displacement callback. Prefer the callback for cavities and nonconvex volumes. Discontinuous UV seam displacement is rejected. Face attributes on new cuts use the nearest original triangle centroid as a fallback. Slots and cut IDs remain separate. Use balance against a matching deformed reference with explicit losses. Total volume alone cannot exclude overlaps.
- fracture.stress solves a weighted anchored graph for XYZ loads. Stiffness is proportional to remaining capacity. It reports overloaded links and unsupported groups. propagate consumes one dose and charges additional demand after breaks, mutating Support and returning events. This is a relative authoring model, not mechanical stress in pascals.
- incremental.update accepts immutable inputs, a version and ordered dependency IDs per task, pure callbacks, an output cache and prior successful state. Persist the returned state only after success. Version callbacks explicitly. Use Path for file content. Split local edits into tile IDs and declare halo dependencies explicitly. No inference of undeclared dependencies or rollback of external callback writes.
- godot.convert and amt_bridge.gd convert_frame distinguish points, vectors and normals. Matrices map local coordinates into the same world. Python uses 4×4 column transforms. godot.preflight(project, bridge_dir, preset) estimates export filters without editing project files. godot.check_pack(project, bridge_dir, pck) mounts a trusted PCK with Godot in an empty temporary project. It checks hashes for raw files and presence of remapped/imported targets for converted resources. It does not certify shader execution, encrypted packs or every target platform.

# Diagnostics

```sh
python -m amt diagnose --coverage
python -m amt diagnose take.wav --loop --reference reference.wav --detail
python -m amt diagnose --operation geometry.box --params '{"size":[1,2,1]}'
python -m amt diagnose path/to/bridge
```

diagnostics.validate checks named arguments without invoking the function. Use amt. for Python names that collide with recipes, cli. for CLI destinations and dsp. for node parameters. Signature checks cannot validate runtime dependencies or replace a recipe build. diagnostics.inspect accepts arrays and live values directly. Select kind='audio' or 'texture' for untyped arrays. Nested results are scanned for nonfinite values. Mesh checks weld coincident positions for edge counting. A boundary is intentional for some meshes. An opposite-edge step matters for tileable textures. A review flag requests interpretation. Invalid inputs may raise AssetError. Whole published projects use the existing integrity and quality audit. Coverage counts are structural, not a count of bespoke artistic evaluators.
