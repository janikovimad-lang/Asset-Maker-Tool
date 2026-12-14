"""Reproduce the listening demo with no recordings or runtime dependencies."""

import sys
from pathlib import Path
from amt import foley as audio
from amt.audio_graph import export_stems


def main(folder):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    tool = audio.body("steel", size=0.28, support="fixed")
    wood = audio.body("wood", form="plate", size=0.8)
    steel = audio.body(
        "steel", form="tube", size=1.35, thickness=0.004, support="suspended"
    )
    floor = audio.body("concrete", form="slab", size=2, support="fixed")
    barrel = audio.body("steel", form="shell", size=0.92, thickness=0.002, wear=0.46)
    clips = [
        (0, audio.contact(tool, wood, force=0.24, duration=0.65, seed=12)),
        (0.72, audio.contact(tool, wood, force=0.53, duration=0.65, seed=12)),
        (1.44, audio.contact(tool, wood, force=1, duration=0.78, seed=12)),
        (2.5, audio.contact(tool, steel, force=0.85, duration=2.5, seed=13)),
        (5.2, audio.contact(barrel, floor, "drop", duration=1.9, seed=14)),
        (7.4, audio.contact(wood, floor, "drag", duration=1.45, seed=15)),
        (9.1, audio.contact("glass", floor, "fracture", duration=1.45, seed=16)),
    ]
    export_stems(root / "barrel", clips[4][1].layers)
    audio.export(audio.sequence(clips, 10.7), root / "foley_demo.wav")
    reference = audio.analyze(clips[3][1])
    candidates = audio.search(clips[4][1], reference, trials=16, keep=2, seed=42)
    audio.export(audio.match(candidates[0]["sound"], reference), root / "matched.wav")
    print([(round(c["score"], 4), c["params"]) for c in candidates])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/foley44")
