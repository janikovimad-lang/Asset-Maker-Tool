"""One small composition. The application supplies all object and style choices."""

from amt import layout as L


def build(seed, exclude=()):
    zone = L.Box((0, 0, 0), (5, 3, 4))

    def tables(scene, rng):
        for asset, width in L.weighted([("wide", 1.8), ("compact", 1.1)], [2, 1], rng):
            for i in rng.permutation(5):
                yield L.against(
                    zone, (width, 0.78, 0.8), "inner_back", uv=(i / 4, 0), asset=asset
                )

    def objects(scene, rng):
        for u in rng.permutation([0.2, 0.5, 0.8]):
            yield L.on(
                scene["table"],
                (0.23, 0.29, 0.2),
                uv=(u, 0.5),
                asset="vase",
                parent="table",
            )

    def accept(scene):
        if not L.reachable(zone, (0.5, 2), (4.5, 2), scene.values(), 0.8, 1.9):
            return "passage"

    return L.solve(
        {
            "table": tables,
            "object": objects,
            "panel": lambda s, r: [
                L.against(zone, (1, 0.6, 0.05), "inner_left", asset="panel")
            ],
            "light": lambda s, r: [
                L.attach(zone, (0.5, 0.3, 0.5), "ceiling", asset="light")
            ],
        },
        seed,
        zone,
        blocked=[L.Box((1.9, 0, 0), (3.1, 2.1, 1))],
        accept=accept,
        exclude=exclude,
    )


if __name__ == "__main__":
    import json

    result = build(42)
    print(json.dumps({k: v for k, v in result.items() if k != "scene"}, indent=2))
