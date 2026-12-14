"""Portable scene data with aligned binary arrays and an optional JavaScript and Godot readers."""

from dataclasses import fields, is_dataclass
from pathlib import Path
import tempfile
import numpy as np
from .common import require, sha, json_write, json_read
from .publication import fresh_preview, publish_directory


def particles(frames):
    """Pack variable particle counts into typed channels with per-frame offsets."""
    frames = list(frames)
    require(frames and {"time", "id"} <= frames[0].keys(), "Expected snapshots")
    keys = set(frames[0]) - {"time"}
    require(not keys.intersection({"times", "offsets"}), "Reserved channel")
    for f in frames:
        require(
            set(f) == keys | {"time"} and all(len(f[k]) == len(f["id"]) for k in keys),
            "Inconsistent channel",
        )
    return _validate(
        dict(
            times=np.array([f["time"] for f in frames], float),
            offsets=np.cumsum([0] + [len(f["id"]) for f in frames]),
            **{k: np.concatenate([f[k] for f in frames]) for k in sorted(keys)}
        )
    )


def _validate(a):
    t, o = a["times"], a["offsets"]
    require(
        t.ndim == 1
        and np.isfinite(t).all()
        and np.all(np.diff(t) > 0)
        and o.shape == (len(t) + 1,)
        and o.dtype.kind in "iu"
        and o[0] == 0
        and np.all(o[1:] >= o[:-1])
        and "id" in a,
        "Invalid frame offsets",
    )
    require(
        all(
            x.ndim and len(x) == o[-1]
            for k, x in a.items()
            if k not in ("times", "offsets")
        ),
        "Channel length mismatch",
    )
    return a


def read_cache(path):
    """Read reactions.export timeline, events and optional NumPy particle cache without pickle."""
    path = Path(path)
    meta = json_read(path / "timeline.json")
    events = json_read(path / "events.json")
    require(meta["schema"] == 1 and len(events) == meta["events"], "Invalid timeline")
    result = dict(events=events, timeline=meta)
    if meta["frames"]:
        with np.load(path / "particles.npz", allow_pickle=False) as archive:
            a = _validate(dict(archive))
            require(
                len(a["times"]) == meta["frames"]
                and set(a) == set(meta["channels"])
                and all(
                    list(v.shape) == meta["channels"][k]["shape"] for k, v in a.items()
                ),
                "Cache metadata mismatch",
            )
            result["particles"] = a
    return result


def _pack(stage, data):
    from .events import Curve
    from .foley import Sound
    from .fracture import Support
    from .volume import Volume

    require(isinstance(data, dict), "Expected a mapping of named objects")
    path = stage / "runtime.bin"
    with path.open("wb") as f:

        def encode(obj):
            if isinstance(obj, np.ndarray):
                if obj.dtype.kind in "OUS":
                    return encode(obj.tolist())
                require(
                    obj.dtype.kind in "fiub" and np.isfinite(obj).all(),
                    "Invalid numeric channel",
                )
                fmt = "<f4"
                if obj.dtype.kind in "iub":
                    fmt = "<i4" if obj.size and obj.min() < 0 else "<u4"
                    lim = np.iinfo(fmt)
                    if obj.size:
                        require(
                            int(obj.min()) >= lim.min and int(obj.max()) <= lim.max,
                            "Integer channel exceeds 32 bits",
                        )
                a = np.asarray(obj, dtype=fmt, order="C")
                require(np.isfinite(a).all(), "Float32 overflow")
                pos = f.tell()
                f.write(a.tobytes())
                return {"$array": fmt, "offset": pos, "shape": list(a.shape)}
            if isinstance(obj, Curve):
                return encode(
                    dict(
                        mode=obj.mode,
                        keys=np.column_stack([obj.t, obj.values]).tolist(),
                    )
                )
            if isinstance(obj, Sound):
                return encode(dict(rate=48000, layers=obj.layers, spec=obj.spec))
            if isinstance(obj, Support):
                return encode(
                    dict(
                        centers=obj.centers,
                        links=obj.pairs,
                        anchors=sorted(obj.anchors, key=str),
                        capacity=obj.capacity,
                        damage=obj.damage,
                    )
                )
            if isinstance(obj, Volume):
                entries = [
                    item for block in obj._blocks.values() for item in block.items()
                ]
                return encode(
                    dict(
                        origin=obj.origin,
                        step=obj.step,
                        cells=obj.cells,
                        indices=np.asarray([i for i, _ in entries], int).reshape(-1, 3),
                        samples=np.asarray([v for _, v in entries], float).reshape(
                            -1, 4
                        ),
                        dirty=sorted(obj._dirty),
                    )
                )
            if is_dataclass(obj):
                return encode({v.name: getattr(obj, v.name) for v in fields(obj)})
            if isinstance(obj, dict):
                require(
                    "$array" not in obj and len(set(map(str, obj))) == len(obj),
                    "Reserved key or duplicate label",
                )
                return {str(k): encode(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [encode(x) for x in obj]
            if isinstance(obj, np.generic):
                return encode(obj.item())
            if isinstance(obj, int) and abs(obj) > 2**53 - 1:
                return str(obj)
            return obj

        tree = encode(data)
    return dict(
        schema=1,
        path=path.name,
        bytes=path.stat().st_size,
        sha256=sha(path),
        units="m",
        up="+Y",
        time="seconds",
        data=tree,
    )


def export(directory, data, target="javascript"):
    """Publish standalone JavaScript, WebGL, WebGPU or Godot data, typed buffers and helpers without a recipe build."""
    from .integration import _HELPERS

    require(target in _HELPERS, "Unsupported runtime target")
    dest = fresh_preview(directory)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "bridge"
        stage.mkdir()
        report = _write_target(stage, target, _pack(stage, data))
        publish_directory(stage, dest)
    return report


def _write_target(stage, target, packed, force=None):
    from .integration import _HELPERS, _SHADERS, verify_bridge
    from importlib.resources import files
    from .forces import shader

    helper = _HELPERS[target]
    aux = {}
    for filename in [helper] + ([_SHADERS[target]] if target in _SHADERS else []):
        (stage / filename).write_bytes(
            files("amt").joinpath("bridge_helpers", filename).read_bytes()
        )
        if filename != helper:
            aux[filename] = sha(stage / filename)
    if force is not None and target != "javascript":
        lang = {"godot": "godot", "webgl": "glsl", "webgpu": "wgsl"}[target]
        filename = "force." + ("gdshaderinc" if target == "godot" else lang)
        (stage / filename).write_text(shader(force, lang), encoding="utf8")
        aux[filename] = sha(stage / filename)
    report = dict(
        schema=1,
        target=target,
        helper=helper,
        helper_sha256=sha(stage / helper),
        auxiliary=aux,
        assets={},
        payloads={},
        payload_bytes=0,
        runtime=packed,
        engine_verified=False,
    )
    json_write(stage / "bridge.json", report)
    verify_bridge(stage)
    return report


def _targets(targets):
    from .integration import _HELPERS

    require(
        isinstance(targets, (list, tuple))
        and targets
        and all(isinstance(t, str) and t in _HELPERS for t in targets)
        and len(targets) == len(set(targets)),
        "Expected distinct runtime targets",
    )


def multiplatform(
    directory, data, targets=("godot", "javascript", "webgl", "webgpu"), *, force=None
):
    """Pack named data once and atomically publish independent verified platform folders with optional force shaders."""
    import shutil
    from .forces import evaluate

    _targets(targets)
    if force is not None:
        require(
            isinstance(data, dict) and "force" not in data, "Reserved data key: force"
        )
        evaluate(force, [[0, 0, 0]])
        data = dict(data, force=force)
    dest = fresh_preview(directory)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp) / "bundle"
        first = root / targets[0]
        first.mkdir(parents=True)
        packed = _pack(first, data)
        report = dict(
            schema=1,
            targets={},
            runtime_sha256=packed["sha256"],
            bytes_per_buffer=packed["bytes"],
        )
        for t in targets:
            stage = root / t
            if stage != first:
                stage.mkdir()
                shutil.copyfile(first / "runtime.bin", stage / "runtime.bin")
            _write_target(stage, t, packed, force)
            report["targets"][t] = sha(stage / "bridge.json")
        json_write(root / "platforms.json", report)
        publish_directory(root, dest)
    return report


def _verify_platforms(root):
    from .integration import verify_bridge

    report = json_read(root / "platforms.json")
    require(
        report["schema"] == 1 and isinstance(report["targets"], dict),
        "Invalid platform manifest",
    )
    _targets(list(report["targets"]))
    for t, digest in report["targets"].items():
        folder = root / t
        manifest = folder / "bridge.json"
        require(
            not folder.is_symlink()
            and not manifest.is_symlink()
            and sha(manifest) == digest,
            t + " manifest mismatch",
        )
        spec = json_read(manifest)
        require(spec["target"] == t, t + " target mismatch")
        if "source_manifest_sha256" in report:
            require(
                spec["source_manifest_sha256"] == report["source_manifest_sha256"],
                t + " source mismatch",
            )
        if "runtime_sha256" not in report:
            require(
                "source_manifest_sha256" in report and "runtime" not in spec,
                "Missing runtime digest",
            )
            verify_bridge(folder)
            continue
        require(
            spec["target"] == t
            and spec["runtime"]["sha256"] == report["runtime_sha256"]
            and spec["runtime"]["bytes"] == report["bytes_per_buffer"],
            t + " runtime mismatch",
        )
        verify_bridge(folder)
    return report
