"""Review the full inventory and require tested delivery routes."""

import ast, json, re
from pathlib import Path
import numpy as np
from amt import (
    diagnostics as d,
    discovery as s,
    forces,
    geometry,
    godot,
    foley,
    relations,
    runtime,
)

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "test_multiplatform": "amt.runtime.multiplatform",
    "test_relations": "amt.relations.arrange amt.relations.trim",
    "test_joint": "amt.relations.joint",
    "test_fields": "amt.forces.field amt.forces.evaluate amt.forces.bake amt.forces.cache amt.forces.shader amt.godot.assembly",
    "test_delivery": "amt.godot.publish gd.make_mesh gd.make_assembly gd.acceleration gd.advance_particles gd.particle_player gd.vector_texture",
}


def test_publication_gate():
    baseline = set(json.loads((ROOT / "tests/catalog.json").read_text()))
    rows = s._index()
    docs = (ROOT / "docs/ASSEMBLY-BRIDGE.md").read_text(encoding="utf8")
    cases = {
        f.name: f
        for f in ast.parse((ROOT / "tests/test_assembly_delivery.py").read_text()).body
        if isinstance(f, ast.FunctionDef)
    }
    assert set(CHECKS) <= cases.keys()
    added = set()
    for case, ids in CHECKS.items():
        for key in ids.split():
            added.add(key)
            assert "`" + key + "`" in docs and key in rows, key
            test = ast.unparse(cases[case])
            assert "assert " in test and (
                key.endswith("make_mesh")
                or key.endswith("acceleration")
                or key.split(".")[-1] in test
            ), key
            sem = s.contract(key)["semantics"]
            if key.startswith("amt."):
                assert (
                    sem["example"]
                    and sem["limitations"]
                    and sem["bridge"].startswith(("godot.", "gd.", "runtime."))
                ), key
                assert sem["diagnostics"] != "diagnostics.validate + inspect"
            else:
                assert sem["returns"] and len(sem["purpose"]) > 25
    assert added <= baseline
    assert set(rows) == baseline, set(rows) ^ (baseline)
    for key in rows:
        c = s.contract(key)
        facts = c["semantics"]
        assert all(facts.get(k) for k in ("call", "bridge", "diagnostics")), key
        if key.startswith("amt."):
            assert all(v.get("meaning") for v in facts["parameters"].values()), key
            assert (
                c["inputs"] is not None
                and c["outputs"]
                and c["purpose"]
                and c["return_contract"]
            ), key
    assert d.coverage()["ok"]
    # Detect a new helper even if discovery's signature regex misses its syntax.
    for ext, prefix, pat in [
        ("gd", "gd", r"^static\s+func\s+([A-Za-z]\w*)"),
        ("mjs", "js", r"^export\s+(?:async\s+)?function\s+(\w+)"),
        ("wgsl", "wgsl", r"^fn\s+(amt_\w+)"),
        ("glsl", "glsl", r"^\w+\s+(amt_\w+)"),
        ("gdshaderinc", "gdshader", r"^\w+\s+(amt_\w+)"),
    ]:
        source = (ROOT / "amt/bridge_helpers" / ("amt_bridge." + ext)).read_text(
            encoding="utf8"
        )
        assert {prefix + "." + k for k in re.findall(pat, source, re.M)} == {
            k for k in rows if k.startswith(prefix + ".")
        }
    for profile in foley.PROFILES:
        assert profile in s.contract("foley.contact")["semantics"]["profiles"]
        assert "amt.foley.contact" in [
            item["id"] for item in s.search(profile, limit=20)
        ]
        assert profile in docs
    assert s.search("protected volume")[0]["id"] == "amt.relations.joint"


def test_delivery_routes(tmp_path):
    m = geometry.box([1, 1, 1])
    parts = relations.arrange(
        {"a": m, "b": m}, [dict(op="flush", part="a", target="b", axis="x")]
    )
    joint = relations.joint(parts["a"], parts["b"])
    assert joint["ok"]
    spec = forces.field(dict(kind="uniform"))
    shader = forces.shader(spec)
    assert d.inspect(shader, operation="forces.shader")["status"] == "ok"
    assert d.inspect("bad", operation="forces.shader")["issues"]
    assert not d.validate("forces.field", {"terms": []})["ok"]
    assert not d.validate(
        "relations.joint", dict(source="a", target="b", wall_min=0.1)
    )["ok"]
    for target in ("javascript", "webgl", "webgpu", "godot"):
        path = tmp_path / target
        output = runtime.export(
            path,
            dict(
                parts=parts,
                trim=relations.trim(m, [0, 0, 0], [1, 0, 0]),
                joint=joint,
                spec=spec,
                samples=forces.evaluate(spec, [[0, 0, 0]]),
                grid=forces.bake(spec, [0] * 3, [1] * 3, [3] * 3),
                cache=forces.cache(spec, [[0, 0, 0]], [0, 0, 0], 0.1),
                audio=foley.contact("leather", "sand", duration=0.1),
            ),
            target=target,
        )
        assert d.inspect(path)["status"] == "ok"
        if target == "godot":
            assert d.inspect(output, operation="godot.publish")["status"] == "ok"


def test_source_evidence():
    assert s.contract("geometry.lathe")["semantics"]["parameters"]["segments"][
        "bounds"
    ] == dict(min=3, max=256)
    assert "mesh" in s.contract("geometry.lathe")["semantics"]["families"]
    assert s.contract("particles.advance")["semantics"]["source_evidence"]["conditions"]
    assert s.contract("foley.Body")["semantics"]["profiles"]


def test_documented_samples(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    guide = (ROOT / "docs/ASSEMBLY-BRIDGE.md").read_text(encoding="utf8")
    samples = guide.split("```python")[1:]
    assert len(samples) >= 3
    for sample in samples:
        exec(compile(sample.split("```")[0], "ASSEMBLY-BRIDGE.md", "exec"), {})
    assert d.inspect(tmp_path / "bridge")["status"] == "ok"


def test_reference_and_contracts():
    reference = (ROOT / "docs/OPERATIONS.md").read_text(encoding="utf8")
    assert set(re.findall(r"^### `([^`]+)`$", reference, re.M)) == set(s._index())
    for key in s._index():
        sem = s.contract(key)["semantics"]
        assert (
            sem["purpose"] and sem["preflight"] and isinstance(sem["required"], list)
        ), key
        if key.startswith(("gd.", "js.", "glsl.", "wgsl.", "gdshader.")):
            assert len(sem["purpose"]) > 25, key
        assert set(sem["required"]) <= s._parameter_names(key) or {
            v.lower() for v in sem["required"]
        } <= s._parameter_names(key), key


def test_signature_parameter_names():
    api = d._guide()["python"]
    by_source = {item["source"]: key for key, item in api.items()}
    for path in (ROOT / "amt").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
            if not isinstance(node, ast.FunctionDef):
                continue
            key = by_source.get("amt/" + path.name + ":" + str(node.lineno))
            if key:
                a = node.args
                names = {
                    arg.arg
                    for arg in [
                        *a.posonlyargs,
                        *a.args,
                        *a.kwonlyargs,
                        a.vararg,
                        a.kwarg,
                    ]
                    if arg
                }
                assert names - {"self", "cls"} == {
                    p["name"] for p in api[key]["parameters"]
                } - {"self", "cls"}, key
