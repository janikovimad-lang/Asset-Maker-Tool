"""Compact discovery over the installed registry, CLI parser and authoring guidance."""

import json
from importlib.resources import files

from . import __version__
from .catalog import catalog
from .contracts import output_family
from .registry import available, recipes


def _overview(commands, query=None):
    guidance = json.loads(
        files("amt").joinpath("authoring_guidance.json").read_text(encoding="utf-8")
    )
    descriptions = catalog()
    terms = (query or "").casefold().split()

    def matches(name, *values):
        if not terms:
            return True
        content = " ".join(
            (name, *(json.dumps(v, ensure_ascii=False) for v in values))
        ).casefold()
        return all(term in content for term in terms)

    groups = {}
    backends = {}
    for name, recipe in sorted(recipes().items()):
        entry = descriptions[name]
        if not matches(
            name,
            entry["summary"],
            entry["outputs"],
            entry["when_to_use"],
            entry["parameters"],
            entry.get("nested_contracts"),
            entry["best_practices"]["operation_choices"],
        ):
            continue
        for backend in recipe.optional:
            if backend not in backends:
                backends[backend] = available(backend)
        group = groups.setdefault(name.split(".")[0], [])
        group.append(
            dict(
                kind=name,
                purpose=entry["summary"],
                family=output_family(name),
                optional_backends=list(recipe.optional),
            )
        )
    operations = {
        name: guidance["cli"][name]["purpose"]
        for name in sorted(commands)
        if matches(name, guidance["cli"][name])
    }
    return {
        "version": __version__,
        "query": query,
        "recipes": groups,
        "commands": operations,
        "backend_detection": backends,
        "detail": "python -m amt describe KIND",
        "python_api": "docs/best_practices/PYTHON_API.md",
        "examples": "docs/best_practices/RECIPE_INDEX.md",
    }


def describe_operation(name, *, brief=False):
    """Describe a documented Python operation without loading its implementation or recipes."""
    from .common import require

    from copy import deepcopy
    from .diagnostics import _guide

    guidance = _guide()
    key = name.removeprefix("amt.")
    require(key in guidance["python"], "Unknown documented Python operation: " + name)
    record = guidance["python"][key]
    contract = guidance["operation_contracts"][key]
    result = {
        "operation": "amt." + key,
        "kind": record["kind"],
        "signature": record["signature"],
        "source": record["source"],
        "guidance": record["guidance"],
        "parameters": record.get("parameters", []),
    }
    result.update(contract)
    result["semantics"] = dict(
        result["semantics"],
        purpose=contract["purpose"],
        preflight="diagnostics.validate(" + repr("amt." + key) + ", params)",
    )
    if not brief:
        broad = {
            "array",
            "none",
            "number",
            "integer",
            "boolean",
            "string",
            "mapping",
            "json_value",
            "asset_file",
            "recipe_params",
            "context",
        }
        families = set(contract["outputs"]) - broad
        candidates = []
        for k, c in guidance["operation_contracts"].items():
            if k == key:
                continue
            shared = families & set(c["inputs"])
            if shared:
                candidates.append((-len(shared), k))
        result["compatible_next"] = ["amt." + k for _, k in sorted(candidates)]
        if key == "audio_graph.render_graph":
            result["nodes"] = guidance.get("audio_graph_nodes", {})
    return deepcopy(result)


def search_operations(query=None, *, limit=20):
    """Search documented operations by name, purpose, parameter or typed data family."""
    from .common import integer

    integer(limit, "limit", 1, 200)
    guidance = json.loads(
        files("amt").joinpath("authoring_guidance.json").read_text(encoding="utf-8")
    )
    contracts = guidance.get("operation_contracts", {})
    terms = (query or "").casefold().split()
    matches = []
    inputs = {t[3:] for t in terms if t.startswith("in:")}
    outputs = {t[4:] for t in terms if t.startswith("out:")}
    terms = [t for t in terms if not t.startswith(("in:", "out:"))]
    for key, record in guidance["python"].items():
        c = contracts[key]
        name = "amt." + key
        if not inputs <= set(c["inputs"]) or not outputs <= set(c["outputs"]):
            continue
        content = " ".join(
            (
                name,
                record["signature"],
                record["guidance"],
                c["purpose"],
                json.dumps(c["parameter_contracts"]),
                c["return_contract"],
                " ".join(c["inputs"] + c["outputs"]),
                c.get("search_terms", ""),
            )
        ).casefold()
        if all(t in content for t in terms):
            score = sum(
                5 * (t in name.casefold()) + 2 * (t in record["signature"].casefold())
                for t in terms
            ) + bool(c)
            item = {
                "operation": name,
                "signature": record["signature"],
                "purpose": c["purpose"],
                "typed": True,
            }
            if c:
                item.update(inputs=c["inputs"], outputs=c["outputs"])
            matches.append((-score, name, item))
    matches.sort(key=lambda t: (t[0], t[1]))
    return {
        "version": __version__,
        "query": query,
        "total_matches": len(matches),
        "returned": min(limit, len(matches)),
        "operations": [m[2] for m in matches[:limit]],
        "detail": "python -m amt describe amt.MODULE.OPERATION",
    }


from functools import lru_cache
import re, unicodedata
from .common import require


def _terms(text):
    text = (
        unicodedata.normalize("NFKD", text.casefold())
        .encode("ascii", "ignore")
        .decode()
    )
    return set(re.findall("[a-z0-9]+", text)) - set(
        "a an and the or on in from to with while for of".split()
    )


@lru_cache(maxsize=1)
def _index():
    from .diagnostics import _guide
    from .catalog import _catalog

    g = _guide()
    from .foley import PROFILES

    aliases = {
        "runtime.multiplatform": "multi platform multiplatform all targets batch platforms export godot javascript webgl webgpu",
        "relations.arrange": "align distribute flush center between parts",
        "relations.joint": "penetration protected volume cavity forbidden wall thickness clearance",
        "relations.trim": "cut shorten cap",
        "forces.field": "portable vector force field vortex acceleration",
        "forces.evaluate": "cpu force accelerate",
        "forces.cache": "precompute particles trajectory",
        "forces.bake": "vector texture 3d sample",
        "forces.shader": "gpu shader gdshader wgsl glsl",
        "godot.publish": "export godot mesh assembly particles cache field",
        "godot.assembly": "godot mesh hierarchy parts material bindings",
        "atelier.transition": "connect different outlines loft",
        "atelier.bridge": "connect outlines loops",
        "joinery.contact": "attach irregular surface floating detect gap",
        "joinery.fit": "attach irregular surface seat flush align fix gap",
        "joinery.diagnose": "floating attach irregular surface diagnose",
        "layout.on": "put place table tabletop",
        "layout.against": "attach mount hang wall",
        "layout.along": "row wall along walls",
        "layout.under": "mount ceiling",
        "layout.solve": "generate layout rules constraints seed",
        "reactions.audio_from_events": "particles to audio contacts sound wav",
        "geometry.box": "cube cuboid",
        "particles.advance": "sphere radius collisions",
        "planar.triangulate": "concave holes polygon",
        "fracture.split": "concave cut break mesh crack cracks",
        "integration.export_bridge": "javascript webgpu webgl runtime",
    }

    aliases.update(
        {
            "fracture.transfer": "detach damaged geometry preserving deformation transfer interior materials attributes",
            "fracture.partition": "voronoi fracture crack cracks irregular fragments",
            "fracture.combine": "combine spatial force fields superposition",
            "fracture.balance": "conservation check mass volume",
            "fracture.stress": "critical structural stress loads bonds",
            "fracture.propagate": "propagate structural damage cracks crack cascade spread propagation bonds",
            "acoustics.timeline": "sound loop seam check spectrum synthetic repetition reference compare audio",
            "lookdev.assembly": "visibility occlusion gaps silhouette hidden parts model",
            "incremental.plan": "what changed rebuild dirty dependencies affected",
            "godot.check_pack": "godot missing files check pck export",
            "godot.preflight": "godot preset export rules include exclusion",
            "diagnostics.inspect": "diagnostics review quality validate problems",
            "audio_graph.render_graph": "mix modulation layers fm",
            "data_core.Field.sample": "sample coordinates grid field",
            "fluid_motion.simulate_pool": "pool obstacles height water",
            "surface_fields.cell_field": "cracks crack texture voronoi edges mask",
            "material_diagnostics.seam_metrics": "texture seam tiling",
            "foley.contact": "contact impact scrape sound material glass metal",
            "particles.simulate": "simulate particle trajectories",
            "animation_ik.solve": "inverse kinematics",
        }
    )
    rows = {}

    aliases["foley.contact"] += (
        " "
        + " ".join(PROFILES)
        + " metal cloth rock"
    )

    def add(key, kind, sig, context, ins=(), outs=(), hint="", priority=0):
        rows[key] = (
            kind,
            sig,
            _terms(key),
            _terms(context),
            _terms(hint),
            set(ins),
            set(outs),
            priority,
        )

    for k, item in g["python"].items():
        c = g["operation_contracts"][k]
        scope = c.get("scope", "python")
        add(
            "amt." + k,
            scope,
            k.split(".")[0] + "." + item["signature"],
            item["signature"]
            + " "
            + c["purpose"]
            + " "
            + " ".join(c["inputs"] + c["outputs"])
            + " "
            + c["return_contract"]
            + " "
            + str(c.get("search_terms", "")),
            c["inputs"],
            c["outputs"],
            aliases.get(k, "") + " " + c.get("search_terms", ""),
            c.get("intent_priority", 0),
        )
    for k, item in _catalog().items():
        add(
            "recipe." + k,
            "recipe",
            "Recipe " + k,
            item["summary"]
            + " "
            + str(item["when_to_use"])
            + " "
            + " ".join(item["parameters"])
            + " "
            + " ".join(item.get("nested_contracts", {})),
            ["recipe_params"],
            [output_family(k)],
        )
    for k, item in g["cli"].items():
        add("cli." + k, "cli", "amt " + k, item["purpose"] + " " + item["usage"])
    for k, item in g["audio_graph_nodes"].items():
        add(
            "dsp." + k,
            "dsp",
            "DSP " + k,
            "audio graph " + str(item),
            ["signal"] if item["inputs"] else [],
            ["signal"],
        )
    for lang, ext, pattern, label in [
        ("gd", "gd", r"^static func ([a-z]\w*)\((.*)\) ->", "Godot"),
        ("js", "mjs", r"^export (?:async )?function (\w+)\((.*?)\)\s*\{", "JS"),
        ("wgsl", "wgsl", r"^fn (amt_\w+)\(([^)]*)\)", "WebGPU"),
        ("glsl", "glsl", r"^\w+ (amt_\w+)\(([^)]*)\)", "WebGL"),
        ("gdshader", "gdshaderinc", r"^\w+ (amt_\w+)\(([^)]*)\)", "Godot shader"),
    ]:
        text = (
            files("amt")
            .joinpath("bridge_helpers", "amt_bridge." + ext)
            .read_text(encoding="utf8")
        )
        for name, args in re.findall(pattern, text, re.M):
            doc = re.search(
                r"^(?://|##) (.+)\n(?:static func|export (?:async )?function|fn|\w+) "
                + re.escape(name)
                + r"\(",
                text,
                re.M,
            )
            tokens = re.sub("([A-Z])", r" \1", name).lower()
            synonyms = {
                "particle_frame": "particles cache snapshot",
                "particleFrame": "particles cache snapshot",
                "read_runtime": "runtime load import",
                "convert_frame": "coordinates conversion",
                "mix_layers": "audio sound",
                "mixLayers": "audio sound",
                "mesh_arrays": "geometry mesh",
                "support_groups": "collapse",
                "fetchRuntime": "runtime load",
            }
            add(
                lang + "." + name,
                "bridge",
                label + " " + name + "(" + args + ")",
                tokens + " " + label + " " + args + (" " + doc[1] if doc else ""),
                hint=label + " " + lang + " " + synonyms.get(name, ""),
            )
    return rows


@lru_cache(maxsize=5)
def _bridge_lines(ext):
    return (
        files("amt")
        .joinpath("bridge_helpers", "amt_bridge." + ext)
        .read_text(encoding="utf8")
        .splitlines()
    )


def contract(name):
    """Describe purpose, invocation, required inputs, checks and handoff for any exact catalogue ID."""
    from copy import deepcopy

    item = deepcopy(_contract(name))
    key = name if name in _index() else "amt." + name
    kind, sig, *_ = _index()[key]
    sem = item["semantics"]
    sem.setdefault(
        "purpose",
        item.get("purpose") or item.get("summary") or item.get("description") or sig,
    )
    sem.setdefault("scope", kind)
    if "required" not in sem:
        if key.startswith("cli."):
            sem["required"] = [
                x["dest"] for x in item["arguments"] if x.get("required")
            ]
        elif key.startswith("recipe."):
            sem["required"] = [
                k
                for k, v in item["parameters"].items()
                if isinstance(v, dict) and v.get("required")
            ]
        else:
            sem["required"] = []
    sem["preflight"] = "diagnostics.validate(" + repr(key) + ", params)"
    return item


def _contract(name):
    """Retrieve a Python, recipe, CLI, DSP or native helper contract by its search identifier."""
    from .diagnostics import _guide
    from .catalog import guide
    from copy import deepcopy

    rows = _index()
    if name not in rows:
        name = "amt." + name
    require(name in rows, "Unknown contract " + name)
    prefix, k = name.split(".", 1)
    if prefix == "amt":
        return describe_operation(name, brief=True)
    if prefix == "recipe":
        item = guide(k)
        item["semantics"] = dict(
            call=item["example"]["run_command"],
            inputs=list(item["parameters"]),
            outputs=item["outputs"],
            checks=item["conditional_requirements"],
            limitations=item["limitations"],
            diagnostics=item["best_practices"]["acceptance_checks"],
            bridge="integration.export_bridge for supported roles",
        )
        return item
    if prefix == "cli":
        item = deepcopy(_guide()["cli"][k])
        item["semantics"] = dict(
            call=item["usage"],
            inputs=[p["dest"] for p in item["arguments"]],
            diagnostics=item["verify"],
            limitations=item["caution"],
            bridge="CLI authoring command, see output roles",
        )
        return item
    if prefix == "dsp":
        item = deepcopy(_guide()["audio_graph_nodes"][k])
        item["semantics"] = dict(
            call="audio_graph.render_graph",
            inputs=item["inputs"],
            parameters=item["params"],
            required=item["required"],
            outputs="48 kHz float signal, mono or stereo depending on node and inputs",
            diagnostics="diagnostics.inspect(kind=audio)",
            bridge="runtime.export signal or Sound",
        )
        return item
    signature = rows[name][1]
    ext = {
        "gd": "gd",
        "js": "mjs",
        "glsl": "glsl",
        "wgsl": "wgsl",
        "gdshader": "gdshaderinc",
    }[prefix]
    key_path = "amt/bridge_helpers/amt_bridge." + ext
    lines = _bridge_lines(ext)
    line = next(
        i
        for i, row in enumerate(lines)
        if re.search(
            r"^(?:export (?:async )?function|static func|fn|\w+) "
            + re.escape(k)
            + r"\(",
            row,
        )
    )
    decl = lines[line]
    ret = (
        decl.split("->")[-1].strip().rstrip(": {")
        if "->" in decl
        else (decl.split()[0] if prefix in ("glsl", "gdshader") else "dynamic")
    )
    purpose = (
        lines[line - 1][2:].strip()
        if line and lines[line - 1].startswith(("##", "//"))
        else k.replace("_", " ")
    )
    key_path += ":" + str(line + 1)
    params = {}
    args = signature.split("(", 1)[1][:-1]
    depth = 0
    start = 0
    for i, c in enumerate(args + ","):
        if c in "({[":
            depth += 1
        if c in ")}]":
            depth -= 1
        if c != "," or depth:
            continue
        arg = args[start:i].strip()
        start = i + 1
        if not arg:
            continue
        key = (
            "options"
            if arg.startswith("{")
            else arg.split(":")[0].split("=")[0].strip().split()[-1]
        )
        params[key] = dict(declaration=arg, required="=" not in arg)
    return dict(
        operation=name,
        parameters=params,
        signature=signature,
        language=prefix,
        scope="bridge",
        semantics=dict(
            call=signature,
            inputs=list(params),
            required=[p for p, v in params.items() if v["required"]],
            diagnostics="diagnostics.validate",
            bridge=prefix,
            source=key_path,
            returns=ret,
            purpose=purpose,
        ),
        source="amt/bridge_helpers",
    )


def search(query, *, limit=5):
    """Search all entry points offline. Return ranked IDs, matched terms and unmet terms for each candidate."""
    require(type(limit) is int and 1 <= limit <= 200, "Limit 1..200")
    filters = {}
    free = []
    literal = query.strip()
    for token in query.lower().split():
        key, sep, val = token.partition(":")
        if sep and key in ("in", "out", "kind", "module", "param"):
            filters.setdefault(key, set()).add(val)
        else:
            free.append(token)
    words = _terms(" ".join(free))
    query_name = " ".join(free)
    ranked = []
    eligible = []
    for key, (kind, sig, names, context, hint, ins, outs, boost) in _index().items():
        if not filters.get("in", set()) <= ins or not filters.get("out", set()) <= outs:
            continue
        if "kind" in filters and kind not in filters["kind"]:
            continue
        if "module" in filters and key.split(".")[1].lower() not in filters["module"]:
            continue
        if "param" in filters:
            if not filters["param"] <= _parameter_names(key):
                continue
        eligible.append(key)
        terms = names | context | hint
        hits = {w for w in words if w in terms}
        exact = query_name in (key.casefold(), key.removeprefix("amt.").casefold())
        if words and not hits and not exact:
            continue
        score = (
            10 * len(hits)
            + 6 * len(names & words)
            + 9 * len(hint & words)
            + boost * bool(hint & words)
        )
        if exact:
            score += 500
        if literal == key or "amt." + literal == key:
            score += 1000
        if key.split(".")[-1] == "box" and query_name == "box":
            score += 15
        if query_name == "fracture":
            score += dict(split=35, partition=32, bonds=29, transfer=27, stress=24).get(
                key.removeprefix("amt.fracture."), 0
            )
        if key.startswith("recipe.material.") and words & {
            "texture",
            "glass",
        }:
            score += 12
        if query_name == key.split(".")[-1].casefold():
            score += 35
        if kind in ("internal", "adapter"):
            score -= 6
        if (
            kind == "bridge"
            and not exact
            and len(words) > 1
            and hits <= {"godot", "gd", "js", "javascript", "webgpu", "webgl"}
        ):
            continue
        if kind == "bridge":
            platform = {
                "gd": {"godot", "gdscript", "gd"},
                "js": {"js", "javascript", "webgpu", "webgl"},
                "wgsl": {"wgsl", "webgpu"},
                "glsl": {"glsl", "webgl"},
                "gdshader": {"godot", "gdshader"},
            }[key.split(".")[0]]
            if not words & platform and not exact and "kind" not in filters:
                continue
            if words & platform and len(hits) > 1:
                score += 15
        if key == "amt.layout.against" and "wall" in words and words & {"mount", "attach", "hang"}:
            score += 30
        if key == "amt.fracture.Support.load" and words & {
            "collapse",
            "cave",
            "collapsing",
        }:
            score += 18
        ranked.append(
            (
                -score,
                key,
                dict(
                    id=key,
                    kind=kind,
                    signature=sig,
                    matched=sorted(hits),
                    unmatched=sorted(words - hits),
                ),
            )
        )
    if not ranked and len(query_name) >= 5 and " " not in query_name:
        from difflib import get_close_matches

        spellings = {}
        for key in eligible:
            for label in (key, key.removeprefix("amt."), key.split(".")[-1]):
                spellings.setdefault(label.lower(), []).append(key)
        for label in get_close_matches(
            query_name, sorted(spellings), n=limit, cutoff=0.82
        ):
            for key in spellings[label]:
                kind, sig = _index()[key][:2]
                ranked.append(
                    (
                        len(ranked),
                        key,
                        dict(
                            id=key,
                            kind=kind,
                            signature=sig,
                            matched=[],
                            unmatched=sorted(words),
                            suggestion=label,
                        ),
                    )
                )
    return [x[2] for x in sorted(ranked)[:limit]]


@lru_cache(maxsize=2048)
def _parameter_names(key):
    item = contract(key)
    params = (
        item["semantics"]["inputs"]
        if key.startswith("cli.")
        else item.get("params", item.get("parameters", {}))
    )
    return frozenset((v["name"] if isinstance(v, dict) else v).lower() for v in params)


def connect(source, target, *, max_steps=3):
    """Find a short typed candidate chain. Shared families do not imply argument or shape compatibility."""
    from collections import deque

    require(type(max_steps) is int and 1 <= max_steps <= 6, "Steps 1..6")
    rows = _index()
    source = source if source in rows else "amt." + source
    target = target if target in rows else "amt." + target
    require(source in rows and target in rows, "Unknown operation")
    broad = set(
        "array none number integer boolean string mapping json_value asset_file recipe_params context implementation_result".split()
    )
    queue = deque([(source, [])])
    seen = {source}
    while queue:
        key, path = queue.popleft()
        if len(path) >= max_steps:
            continue
        for other in [target, *rows]:
            if other in seen or (other != target and rows[other][0] != "python"):
                continue
            shared = sorted((rows[key][6] & rows[other][5]) - broad)
            if not shared:
                continue
            link = dict(
                source=key,
                target=other,
                families=shared,
                additional_inputs=sorted(rows[other][5] - set(shared)),
            )
            if key.startswith("amt."):
                from .diagnostics import _guide

                extracts = (
                    _guide()["operation_contracts"][key[4:]]
                    .get("semantics", {})
                    .get("extract", {})
                )
                link["extract"] = {k: extracts[k] for k in shared if k in extracts}
            if other == target:
                return dict(
                    candidate=True,
                    links=path + [link],
                    verify="Check units, frame, shape and required parameters before calling.",
                )
            seen.add(other)
            queue.append((other, path + [link]))
    return dict(candidate=False, links=[])


def _find(query):
    return [x["signature"] for x in search(query)]
