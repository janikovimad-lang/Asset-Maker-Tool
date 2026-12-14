"""Non-generating checks for the entire catalogue plus targeted numerical reviews."""

from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from dataclasses import fields, is_dataclass
import json
import numpy as np
from .common import require
from .catalog import catalog, parameter_issues, _catalog


@lru_cache(maxsize=1)
def _guide():
    return json.loads(
        files("amt").joinpath("authoring_guidance.json").read_text(encoding="utf8")
    )


def coverage():
    """Compare every indexed operation contract and recipe against the available inventory."""
    from .registry import recipes

    g = _guide()
    bad = []
    for name in (
        set(g["source_inventory"]) | set(g["python"]) | set(g["operation_contracts"])
    ):
        entry = g["python"].get(name, {})
        c = g["operation_contracts"].get(name, {})
        if not (
            name in g["source_inventory"]
            and c.get("outputs")
            and c.get("purpose")
            and c.get("semantics")
            and c["semantics"].get("call")
            and c["semantics"].get("diagnostics")
            and c["semantics"].get("bridge")
            and set(c.get("semantics", {}).get("parameters", {}))
            == set(c.get("parameter_contracts", {}))
            and c.get("return_contract")
            and set(c.get("parameter_contracts", {}))
            == {p["name"] for p in entry.get("parameters", [])}
        ):
            bad.append(name)
    from .discovery import _index

    index = _index()
    bad.extend(set(recipes()) ^ set(catalog()))
    for prefix, names in [
        ("amt", g["python"]),
        ("recipe", recipes()),
        ("cli", g["cli"]),
        ("dsp", g["audio_graph_nodes"]),
    ]:
        bad.extend(prefix + "." + k for k in names if prefix + "." + k not in index)
    from .discovery import contract

    modules = {}
    for key in index:
        prefix, local = key.split(".", 1)
        group = (
            prefix + "." + local.split(".")[0]
            if prefix in ("amt", "recipe")
            else prefix
        )
        modules[group] = modules.get(group, 0) + 1
        try:
            sem = contract(key)["semantics"]
            if (
                not all(
                    sem.get(k) for k in ("call", "diagnostics", "bridge", "purpose")
                )
                or "required" not in sem
            ):
                bad.append(key)
        except (ValueError, KeyError, TypeError, IndexError, StopIteration):
            bad.append(key)
    return dict(
        modules=dict(sorted(modules.items())),
        ok=not bad,
        missing=sorted(bad),
        bridge=sum(v[0] == "bridge" for v in index.values()),
        searchable=len(index),
        python=len(g["python"]),
        recipes=len(recipes()),
        cli=len(g["cli"]),
        audio_nodes=len(g["audio_graph_nodes"]),
    )


def validate(operation, params):
    """Check named parameter structure for Python, recipes, cli.NAME or dsp.NAME without executing the operation."""
    g = _guide()
    name = operation.removeprefix("amt.")
    require(isinstance(params, dict), "Expected a parameter mapping")
    problems = []
    from .discovery import _index

    if (
        operation not in _index()
        and "amt." + operation not in _index()
        and operation not in _catalog()
    ):
        return dict(
            ok=False,
            operation=operation,
            scope="named arguments",
            issues=["Unknown operation " + operation],
        )
    if name.startswith("recipe."):
        name = name[7:]
    if not operation.startswith("amt.") and name in _catalog():
        problems = parameter_issues(name, params)
    else:
        if name.startswith(("gd.", "js.", "glsl.", "wgsl.", "gdshader.")):
            from .discovery import contract

            declared = contract(name)["parameters"]
        elif operation.startswith("cli."):
            args = g["cli"][name[4:]]["arguments"]
            declared = {p["dest"]: p for p in args}
        elif name.startswith("dsp."):
            node = g["audio_graph_nodes"][name[4:]]
            declared = {k: dict(required=k in node["required"]) for k in node["params"]}
            for k, (lo, hi) in node.get("bounds", {}).items():
                if k in params and (
                    type(params[k]) not in (int, float)
                    or not lo <= params[k] <= hi
                    or (k == "order" and type(params[k]) is not int)
                ):
                    problems.append("Out of range " + k)
            if name == "dsp.filter":
                mode = params.get("type")
                if mode not in ("lowpass", "highpass", "bandpass", "bandstop"):
                    problems.append("Invalid filter type")
                if "hz" in params:
                    hz = params["hz"]
                    edges = hz if mode in ("bandpass", "bandstop") else [hz]
                    if (
                        not isinstance(edges, (tuple, list))
                        or len(edges) != (2 if mode in ("bandpass", "bandstop") else 1)
                        or not all(
                            type(v) in (float, int) and 0 < v < 24000 for v in edges
                        )
                        or (len(edges) == 2 and edges[1] <= edges[0])
                    ):
                        problems.append("Invalid filter edges")
            if name == "dsp.input" and params.get("fit", "exact") not in (
                "exact",
                "pad_trim",
            ):
                problems.append("Invalid fit")
            if (
                name == "dsp.dsp"
                and not problems
                and params.get("highpass_hz", 20) >= params.get("lowpass_hz", 22000)
            ):
                problems.append("Inverted filter band")
        else:
            declared = {
                p["name"]: p
                for p in g["python"][name]["parameters"]
                if p["name"] not in ("self", "cls")
            }
        if name in g["operation_contracts"]:
            facts = g["operation_contracts"][name]["semantics"]
            for k, rule in facts["parameters"].items():
                if k not in params or params[k] is None:
                    continue
                value = params[k]
                if "choices" in rule and (
                    not isinstance(value, str) or value not in rule["choices"]
                ):
                    problems.append("Invalid choice " + k)
                if rule.get("scalar_type") == "integer" and type(value) is not int:
                    problems.append("Expected integer " + k)
                if rule.get("scalar_type") == "number" and (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or (isinstance(value, float) and not np.isfinite(value))
                ):
                    problems.append("Expected finite number " + k)
                if "length" in rule and (
                    not isinstance(value, (list, tuple, np.ndarray))
                    or (isinstance(value, np.ndarray) and value.ndim != 1)
                    or len(value) != rule["length"]
                    or any(isinstance(i, (list, tuple, np.ndarray)) for i in value)
                ):
                    problems.append("Invalid vector length " + k)
                if "bounds" in rule:
                    try:
                        a = np.asarray(params[k])
                        if (
                            a.dtype.kind not in "ifu"
                            or not np.isfinite(a).all()
                            or (
                                "min" in rule["bounds"]
                                and np.any(a < rule["bounds"]["min"])
                            )
                            or (
                                "max" in rule["bounds"]
                                and np.any(a > rule["bounds"]["max"])
                            )
                        ):
                            problems.append("Out of range " + k)
                    except (TypeError, ValueError):
                        problems.append("Invalid number " + k)
        extra = any(p.get("kind") == "var_keyword" for p in declared.values())
        for key, p in declared.items():
            if p.get("required") and key not in params:
                problems.append("Missing " + key)
            if (
                p.get("choices")
                and key in params
                and (name, key) != ("cli.bridge", "target")
                and params[key] not in p["choices"]
            ):
                problems.append("Invalid choice " + key)
        if not extra:
            problems.extend(
                "Unknown " + k for k in sorted(params.keys() - declared.keys())
            )
    if (
        name
        in (
            "integration.export_bridge",
            "integration.plan_bridge",
            "runtime.export",
            "cli.bridge",
        )
        and "target" in params
    ):
        from .runtime import _targets

        target = params["target"]
        try:
            if isinstance(target, str):
                _targets([target])
            else:
                require(
                    name in ("cli.bridge", "integration.export_bridge"),
                    "Expected one target",
                )
                _targets(target)
        except ValueError as err:
            problems.append(str(err))
    if name == "runtime.multiplatform":
        from .runtime import _targets

        try:
            if "targets" in params:
                _targets(params["targets"])
            data = params.get("data", {})
            require(isinstance(data, dict), "Expected named data")
            if params.get("force") is not None:
                from .forces import evaluate

                require("force" not in data, "Reserved data key: force")
                evaluate(params["force"], [[0, 0, 0]])
        except (ValueError, KeyError, TypeError) as err:
            problems.append(str(err))
    if name.startswith("forces.") or name == "godot.publish":
        from .forces import field

        try:
            if name == "forces.field":
                field(*params.get("terms", []))
            else:
                spec = params.get("spec", params.get("forces"))
                if spec is not None:
                    field(*spec["terms"])
            if name == "forces.shader" and params.get("language", "godot") not in (
                "godot",
                "glsl",
                "wgsl",
            ):
                problems.append("Invalid language")
        except (ValueError, TypeError, KeyError) as err:
            problems.append("Invalid expression: " + str(err))
    if name == "relations.joint":
        if params.get("penetration_max") and params.get("direction") is None:
            problems.append("Missing direction")
        if params.get("wall_min") and params.get("protected_volume") is None:
            problems.append("Missing protected_volume")
        if params.get("mode", "required") not in ("required", "optional", "forbidden"):
            problems.append("Invalid mode")
    if name in (
        "foley.contact",
        "foley.body",
        "foley.Body",
        "foley.from_field",
        "audio.event",
    ):
        from .foley import PROFILES

        for key in ("material", "a", "b"):
            v = params.get(key)
            if isinstance(v, dict):
                v = v.get("material")
            if isinstance(v, str) and v not in PROFILES:
                problems.append("Unknown profile " + v)
    return dict(
        ok=not problems, operation=operation, scope="named arguments", issues=problems
    )


def _scan(value, flags, metrics, path, seen):
    from .geometry import Mesh
    from .fracture import Piece, Support
    from .data_core import Field
    from .particles import ParticleSet
    from .events import EventStream

    if isinstance(value, (int, float, np.number, np.bool_)):
        if not np.isfinite(value):
            flags.append(path + ":nonfinite")
        return
    if value is None or isinstance(value, (str, bytes, Path)):
        return
    if id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, Mesh):
        from .atelier import _top

        try:
            value.validate()
            _, _, _, _, _, count = _top(value)
        except (ValueError, IndexError, TypeError) as error:
            flags.append(path + ":invalid_mesh")
            metrics[path] = {"reason": str(error)}
            return
        edges = int(np.sum(count == 1))
        nonmanifold = int(np.sum(count > 2))
        metrics[path] = dict(
            triangles=len(value.triangles), open_edges=edges, nonmanifold=nonmanifold
        )
        if edges:
            flags.append(path + ":open_boundary")
        if nonmanifold:
            flags.append(path + ":nonmanifold")
        return
    if isinstance(value, Piece):
        if len(value.slots) != len(value.mesh.triangles) or len(value.cuts) != len(
            value.slots
        ):
            flags.append(path + ":face_metadata")
        _scan(value.mesh, flags, metrics, path + ".mesh", seen)
        return
    if isinstance(value, Support):
        metrics[path] = dict(
            broken=int(np.sum(value.damage >= 1)),
            unsupported=sum(not x["supported"] for x in value.groups()),
        )
        if metrics[path]["unsupported"]:
            flags.append(path + ":unsupported")
        if not np.all((value.damage >= 0) & (value.damage <= 1)):
            flags.append(path + ":damage_range")
        return
    if isinstance(value, ParticleSet):
        if (value.lifetime <= 0).any():
            flags.append(path + ":lifetime")
        value = vars(value)
    if isinstance(value, Field):
        value = value.values
    if isinstance(value, EventStream):
        if any(a["time"] > b["time"] for a, b in zip(value, value[1:])):
            flags.append(path + ":time_order")
    if isinstance(value, np.ndarray):
        if not value.size:
            flags.append(path + ":empty")
        elif value.dtype.kind in "biufc" and not np.isfinite(value).all():
            flags.append(path + ":nonfinite")
        elif value.dtype.kind == "O":
            flags.append(path + ":object_array_unchecked")
        return
    if is_dataclass(value) and not isinstance(value, type):
        value = {x.name: getattr(value, x.name) for x in fields(value)}
    if isinstance(value, dict):
        rows = value.items()
    elif isinstance(value, (list, tuple)):
        rows = enumerate(value)
    elif hasattr(value, "__dict__") and not callable(value):
        rows = vars(value).items()
    else:
        flags.append(path + ":unchecked_type")
        return
    for key, v in rows:
        _scan(v, flags, metrics, path + "." + str(key), seen)


def inspect(
    value,
    *,
    kind="auto",
    reference=None,
    loop=False,
    links=(),
    joints=(),
    size=96,
    detail=False,
    operation=None
):
    """Review a value, a decoded buffer, a file, an assembly or a published directory. Report issues without editing inputs."""
    from .geometry import Mesh
    from .foley import Sound
    from .quality_metrics import file_metrics

    flags = []
    metrics = {}
    op = (operation or "").removeprefix("amt.")
    if op == "forces.shader" and kind == "auto":
        kind = "shader"
    path = Path(value) if isinstance(value, (Path, str)) and kind != "shader" else None
    if kind == "auto":
        if (
            isinstance(value, dict)
            and isinstance(value.get("kind"), str)
            and value.get("kind") in ("forces", "assembly", "joint")
            and (value["kind"] != "assembly" or "nodes" in value)
        ):
            kind = "bundle"
        elif (
            isinstance(value, dict) and {"times", "offsets", "position"} <= value.keys()
        ):
            kind = "cache"
        elif path:
            kind = (
                (
                    "platforms"
                    if (path / "platforms.json").exists()
                    else "bridge" if (path / "bridge.json").exists() else "project"
                )
                if path.is_dir()
                else {
                    ".wav": "audio",
                    ".png": "texture",
                    ".json": "json",
                    ".npy": "array",
                }.get(path.suffix.lower(), "file")
            )
        elif isinstance(value, Sound):
            kind = "audio"
        elif (
            isinstance(value, dict)
            and value
            and all(isinstance(m, Mesh) for m in value.values())
        ):
            kind = "assembly"
        else:
            kind = "structure"
    if kind == "shader":
        if (
            not isinstance(value, str)
            or "amt_force(" not in value
            or value.count("{") != value.count("}")
            or "return a;" not in value
        ):
            flags.append("invalid_force_source")
        metrics["check"] = "source structure only"
    elif kind == "bundle":
        try:
            if value["kind"] == "forces":
                from .forces import field

                metrics["terms"] = len(field(*value["terms"])["terms"])
            elif value["kind"] == "joint":
                flags.extend(value["issues"])
                metrics.update(value)
            else:
                from .godot import assembly

                names = set()
                for row in value["nodes"]:
                    k = row["name"]
                    require(
                        k not in names
                        and (not row["parent"] or row["parent"] in names),
                        "Invalid hierarchy",
                    )
                    names.add(k)
                    mat = np.eye(4)
                    mat[:3] = np.reshape(row["matrix"], (3, 4))
                    assembly(
                        {k: value["meshes"][row["mesh"]]},
                        transforms={k: mat},
                        materials={k: row["material"]},
                    )
                require(names, "Empty assembly")
                metrics["nodes"] = len(names)
        except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
            flags.append("invalid_" + value["kind"])
            metrics["reason"] = str(error)
    elif kind == "cache":
        from .runtime import _validate

        try:
            _validate(value)
            require(
                len(value["times"])
                and value["position"].shape == (len(value["id"]), 3),
                "Invalid cache positions",
            )
            metrics["frames"] = len(value["times"])
            _scan(value, flags, metrics, "cache", set())
        except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
            flags.append("invalid_cache")
            metrics["reason"] = str(error)
    elif kind == "audio":
        from .acoustics import timeline

        metrics = timeline(
            value.mix() if isinstance(value, Sound) else value,
            reference=reference,
            loop=loop,
        )
        flags.extend(metrics.pop("flags"))
        if metrics["peak_dbfs"] > 0:
            flags.append("over_full_scale")
        if not detail:
            for k in ("timeline", "columns", "band_edges_hz"):
                metrics.pop(k, None)
        metrics["synthetic_cues"] = [
            k for k in flags if k in ("stable_narrow_tone", "periodic_waveform")
        ]
    elif kind == "assembly":
        from .lookdev import assembly

        metrics = assembly(value, links, size=size)
        if joints:
            from .relations import joint

            metrics["joints"] = []
            for item in joints:
                options = dict(item)
                pair = [options.pop(k) for k in ("source", "target")]
                if isinstance(options.get("protected_volume"), str):
                    options["protected_volume"] = value[options["protected_volume"]]
                report = joint(value[pair[0]], value[pair[1]], **options)
                metrics["joints"].append(dict(parts=pair, **report))
                flags.extend(report["issues"])
        for k in ["issues", "unseen", "subpixel_risk"]:
            if metrics[k]:
                flags.append("joint" if k == "issues" else k)
        if not detail:
            metrics.pop("pixels")
    elif kind == "texture":
        from PIL import Image
        from .material_diagnostics import seam_metrics

        if path:
            with Image.open(path) as im:
                value = np.asarray(im)
        maps = value if isinstance(value, dict) else {"image": value}
        for name, a in maps.items():
            a = np.asarray(a, float)
            require(a.ndim in (2, 3) and a.size > 0, "Expected HxW or HxWxC")
            if not np.isfinite(a).all():
                flags.append(name + ":nonfinite")
                continue
            seams = seam_metrics({name: a})[name]
            metrics[name] = dict(
                shape=list(a.shape),
                std=float(a.std()),
                seam_ratio=[seams[k]["ratio"] for k in ("u", "v")],
            )
            if any((v or 0) > 5 for v in metrics[name]["seam_ratio"]):
                flags.append(name + ":edge_difference")
    elif kind == "platforms":
        from .runtime import _verify_platforms

        try:
            metrics = _verify_platforms(path)
        except (KeyError, TypeError, ValueError, OSError, AttributeError) as err:
            flags.append("invalid_platform_bundle: " + str(err))
    elif kind == "bridge":
        from .integration import verify_bridge

        metrics = verify_bridge(path)
    elif kind == "project":
        from .quality import audit

        report = audit(path)
        metrics = report if detail else report["summary"]
        if report["summary"].get("error") or report["summary"].get("review"):
            flags.append("project_review")
    elif kind == "file":
        metrics = file_metrics(path)
        if metrics.get("type") == "other":
            flags.append("metadata_only")
        if metrics.get("warnings") or metrics.get("metric_warning"):
            flags.append("file_warning")
    else:
        require(kind in ("structure", "array", "json"), "Unknown diagnostics kind")
        if kind == "json" and path:
            value = json.loads(path.read_text(encoding="utf8"))
        if kind == "array" and path:
            value = np.load(path, allow_pickle=False)
        _scan(value, flags, metrics, "result", set())
    if operation:
        key = operation.removeprefix("amt.")
        contract = _guide()["operation_contracts"][key]
        metrics["expected"] = contract["outputs"]
        if op == "forces.evaluate" and (
            np.ndim(value) != 2 or np.shape(value)[-1] != 3
        ):
            flags.append("expected_xyz")
        if op == "forces.bake" and (
            getattr(value, "axes", None) != ("z", "y", "x")
            or value.values.ndim != 4
            or value.values.shape[-1] != 3
        ):
            flags.append("expected_zyx_vectors")
        if op == "godot.publish" and (
            not isinstance(value, dict)
            or value.get("target") != "godot"
            or "runtime" not in value
        ):
            flags.append("invalid_bridge_report")
        if (
            op in ("relations.joint", "godot.assembly", "forces.field")
            and kind != "bundle"
        ):
            flags.append("expected_bundle")
        if op == "forces.cache" and kind != "cache":
            flags.append("expected_cache")
        if value is None and "none" not in contract["outputs"]:
            flags.append("unexpected_none")
        if contract["outputs"] == ["mesh"] and not isinstance(value, Mesh):
            flags.append("expected_mesh")
    return dict(
        status="review" if flags else "ok",
        kind=kind,
        issues=flags if detail else flags[:8],
        issue_count=len(flags),
        metrics=metrics,
    )
