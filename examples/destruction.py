"""One abstract solid, two material regions, one stream for particles and sound."""

import numpy as np
from amt import atelier, fracture, geometry, lookdev, particles, foley, reactions


def study():
    rng = np.random.default_rng(42)
    mesh = geometry.box([1, 1, 1], bevel=0.035, segments=2)
    parts = fracture.partition(mesh, rng.uniform(-0.45, 0.45, (7, 3)), tile=0.5)
    centers = {k: np.array(p.measure()["center"]) for k, p in parts.items()}
    graph = fracture.Support(centers, fracture.bonds(parts), [0])
    events = graph.load(2, time=0.12)
    breaks = events.filter(kind="break")
    cloud = particles.emit(breaks, 3, speed=0.5, spread=80)
    take = foley.contact("wood", "concrete")
    mix = reactions.audio_from_events(
        breaks, take, 1.2, gain=lambda e: 0.2 * e["intensity"]
    )
    grain = rng.uniform(0.64, 1, (256, 256, 1)).repeat(3, axis=2)
    scene = []
    for k, p in parts.items():
        for slot, color in [
            ("outside", [0.025, 0.16, 0.19]),
            ("inside", [0.96, 0.46, 0.16]),
        ]:
            region = atelier.select(p.mesh, slots=p.slots, slot=slot)
            if region.faces.any():
                item = atelier.split(region).moved(centers[k] * 0.64)
                scene.append(
                    (
                        item,
                        dict(
                            color=color,
                            basecolor=grain,
                            roughness=0.68 if slot == "inside" else 0.32,
                        ),
                    )
                )
    return scene, cloud, mix


if __name__ == "__main__":
    scene, cloud, mix = study()
    lookdev.render(scene, "study.png", size=768, zoom=1.13)
    print(len(cloud.position), "particles,", len(mix), "audio samples")
