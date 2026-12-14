"""Synchronise the shipped inventory with AST definitions and the actual CLI parser."""

import argparse, ast, json, sys
from pathlib import Path
from unittest.mock import patch
from collections import defaultdict

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from amt import __version__
from amt.cli import main

path = root / "amt/authoring_guidance.json"
g = json.loads(path.read_text(encoding="utf8"))
g["version"] = __version__


class Stop(Exception):
    pass


with patch.object(
    argparse.ArgumentParser, "parse_args", autospec=True, side_effect=Stop
) as parse:
    try:
        main([])
    except Stop:
        pass
parser = parse.call_args.args[0]
for k, p in next(
    x for x in parser._actions if isinstance(x, argparse._SubParsersAction)
).choices.items():
    record = g["cli"].setdefault(
        k,
        dict(
            purpose=p.description or "Review assets and operation contracts",
            caution="Check input data and report limitations.",
            verify="Inspect issue codes and coverage.",
        ),
    )
    record["arguments"] = [
        dict(
            dest=a.dest,
            flags=a.option_strings,
            nargs=a.nargs,
            required=a.required,
            choices=list(a.choices) if a.choices is not None else None,
        )
        for a in p._actions
        if a.dest != "help"
    ]
    record["usage"] = " ".join(p.format_usage().strip().removeprefix("usage: ").split())
io = {
    "acoustics.timeline": "signal audio_file:audio_report",
    "lookdev.assembly": "mesh:assembly_report",
    "fracture.combine": "positions field:positions",
    "fracture.transfer": "mesh piece:piece face_attributes",
    "fracture.stress": "support:stress_report",
    "fracture.propagate": "support:event_stream",
    "fracture.balance": "mesh piece:balance_report",
    "godot.convert": "positions rotation_matrix:positions",
    "godot.preflight": "bridge_report:export_report",
    "godot.check_pack": "bridge_report asset_file:export_report",
    "incremental.plan": "mapping:build_order",
    "incremental.update": "mapping:build_order",
    "incremental.fingerprint": "array asset_file:sha256",
    "diagnostics.inspect": "asset_file mesh signal field:report",
    "diagnostics.validate": "mapping:validation_issues",
    "diagnostics.coverage": ":report",
    "discovery.search": "string:report",
    "discovery.contract": "string:role_contract",
    "discovery.connect": "string:report",
}
from contracts import operations

io.update({k: v[0] for k, v in operations.items()})
param = dict(
    joints="Solid contact rules by named source and target, with an optional protected volume",
    source="Source object or path as specified by the operation",
    reference="Optional reference buffer or WAV path, compared in normalised time",
    steps="Integer number of time bins from 1 to 256",
    loop="Enable channel-wise end-to-start seam test",
    parts="Rest-space pieces or named meshes in one common frame",
    rest="Closed original mesh in metres",
    deformed="Mesh with source vertex order and triangle indices",
    attributes="Per-source-triangle arrays keyed by attribute name",
    interior="Callback on Nx3 interior points returning XYZ displacement in metres",
    support="Existing fracture.Support graph",
    loads="Node IDs mapped to XYZ loads in capacity units",
    exposure="Nonnegative dimensionless dose",
    time="Event timestamp in seconds",
    fields="Sequence of XYZ grids, vector arrays or point callbacks",
    weights="One multiplier for each field",
    points="Finite Nx3 positions in grid frame",
    links="Declared ordered pairs of part IDs, upper then lower",
    views="Directions from centre toward camera",
    size="Square viewport width in pixels",
    project="Godot project root directory",
    directory="Bridge folder inside the project",
    preset="Exact preset name, optional for one preset",
    pack="Trusted exported PCK file",
    godot="Editor executable on PATH or explicit path",
    tasks="Output ID to version and ordered dependency IDs",
    inputs="Named immutable inputs, use Path for files",
    builders="Pure callbacks keyed by output ID",
    cache="Mutable output mapping, published on success",
    previous="Prior successful state of fingerprints",
    missing="Force regeneration of these missing results and their dependents",
    density="Source density in kg per cubic metre",
    densities="Optional per-piece density values in kg per cubic metre",
    removed="Removed volume and mass in cubic metres and kg",
    tolerance="Allowed relative balance error or joint tolerance in metres",
    ctx="Build context supplied by AMT",
    p="Recipe parameters or module-local input",
    query="Natural intent or operation name with optional filters",
)
inv = g["source_inventory"]
api = g["python"]
contracts = g["operation_contracts"]
seen = set()


def add(f, n, name):
    key = f.stem + "." + name
    seen.add(key)
    src = "amt/" + f.name + ":" + str(n.lineno)
    if key not in inv:
        signature = name + "(" + ast.unparse(n.args) + ")"
        inv[key] = dict(signature=signature, kind="function", documented=True)
    record = inv[key]
    record["source"] = src
    if key == "diagnostics.inspect" or key in operations:
        api.pop(key, None)
        record["signature"] = name + "(" + ast.unparse(n.args) + ")"
    if key in api:
        api[key]["source"] = src
        return
    record["documented"] = True
    params = []
    if isinstance(n, ast.FunctionDef):
        a = n.args
        positional = a.posonlyargs + a.args
        for arg, default in zip(
            positional + a.kwonlyargs,
            [None] * (len(positional) - len(a.defaults))
            + list(a.defaults)
            + list(a.kw_defaults),
        ):
            if arg.arg in ("self", "cls"):
                continue
            row = dict(
                name=arg.arg,
                kind=(
                    "keyword_only"
                    if arg in a.kwonlyargs
                    else (
                        "positional_only"
                        if arg in a.posonlyargs
                        else "positional_or_keyword"
                    )
                ),
                required=default is None,
            )
            if default is not None:
                row["default_expression"] = ast.unparse(default)
            params.append(row)
        for arg, kind in [(a.vararg, "var_positional"), (a.kwarg, "var_keyword")]:
            if arg:
                params.append(dict(name=arg.arg, kind=kind, required=False))
    if isinstance(n, ast.ClassDef):
        params = [
            dict(
                name=x.target.id, kind="positional_or_keyword", required=x.value is None
            )
            for x in n.body
            if isinstance(x, ast.AnnAssign) and isinstance(x.target, ast.Name)
        ]
    purpose = (ast.get_docstring(n) or key.replace("_", " ")).splitlines()[0]
    adapters = record.get("recipe_adapters", [])
    if adapters:
        purpose = "Build via manifest recipe " + ", ".join(adapters) + ". " + purpose
    guidance = (
        purpose + " Inspect the contract and source before composing."
        if len(purpose) < 40
        else purpose
    )
    api[key] = dict(
        signature=record["signature"],
        source=src,
        kind=record["kind"],
        parameters=params,
        guidance=guidance,
    )
    left, right = io.get(
        key,
        (
            "context recipe_params:asset_entry"
            if adapters
            else "context:implementation_result"
        ),
    ).split(":")
    contracts[key] = dict(
        inputs=left.split(),
        outputs=right.split(),
        purpose=purpose,
        parameter_contracts={
            x["name"]: param.get(x["name"], "See " + key + " for " + x["name"])
            for x in params
        },
        compatibility="Check the actual return shape and coordinate conventions before reuse.",
        return_contract=(
            purpose
            if key in io
            else "Implementation result of "
            + key
            + ". Inspect source before direct use."
        ),
        scope="python" if key in io else "adapter" if adapters else "internal",
    )


for f in sorted((root / "amt").glob("*.py")):
    if f.name.startswith("__"):
        continue
    for n in ast.parse(f.read_text(encoding="utf8")).body:
        if not isinstance(n, (ast.ClassDef, ast.FunctionDef)) or n.name.startswith("_"):
            continue
        add(f, n, n.name)
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef) and (
                    not m.name.startswith("_") or m.name == "__call__"
                ):
                    add(f, m, n.name + "." + m.name)
assert seen == set(inv)
g["counts"].update(
    python_operations=len(api),
    operation_contracts=len(contracts),
    source_symbols=len(inv),
    cli_commands=len(g["cli"]),
)
from semantics import enrich

enrich(root, g)
path.write_text(json.dumps(g, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
rows = [
    "# Python API",
    "",
    "Use `python -m amt describe amt.geometry.box` for details. Internal helpers can require build context.",
]
module = ""
for key, item in sorted(api.items()):
    if module != key.split(".")[0]:
        module = key.split(".")[0]
        rows.extend(["", "## " + module, ""])
    link = item["source"].replace(":", "#L")
    rows.append(
        f"- [`amt.{key}`](../../{link}) · `{item['signature']}` — {item['guidance']}"
    )
(root / "docs/best_practices/PYTHON_API.md").write_text(
    "\n".join(rows) + "\n", encoding="utf8"
)
print(g["counts"])

# Read the newly written records even if a CLI import populated a cache.
from amt import diagnostics, discovery

diagnostics._guide.cache_clear()
discovery._index.cache_clear()
rows = [
    "# Operation reference",
    "",
    "Use the exact ID with `python -m amt describe ID`. Required names refer to named arguments. Pass graph connections separately for DSP nodes. Internal functions can require a build context.",
    "",
]
section = None
for key, (kind, sig, *_) in sorted(discovery._index().items()):
    group = (
        ".".join(key.split(".")[:2])
        if key.startswith(("amt.", "recipe."))
        else key.split(".")[0]
    )
    if section != group:
        rows.extend(["## " + group, ""])
        section = group
    item = discovery.contract(key)
    sem = item["semantics"]
    rows.extend(
        [
            "### `" + key + "`",
            "",
            sem["purpose"],
            "",
            "`" + sig + "`",
            "",
            "- Required names • " + (", ".join(sem["required"]) or "none declared"),
            "- Result • "
            + str(
                item.get("return_contract")
                or sem.get("outputs")
                or sem.get("returns")
                or sem["diagnostics"]
            ),
            "- Check • " + str(sem["diagnostics"]),
            "- Delivery • " + sem["bridge"],
        ]
    )
    for name, info in sem.get("parameters", {}).items():
        if isinstance(info, dict):
            constraints = {
                k: v
                for k, v in info.items()
                if k
                in (
                    "length",
                    "bounds",
                    "choices",
                    "unit_hint",
                    "scalar_type",
                    "default_expression",
                )
            }
            rows.append(
                "- `"
                + name
                + "` • "
                + info["meaning"]
                + (
                    " • `" + json.dumps(constraints, ensure_ascii=False) + "`"
                    if constraints
                    else ""
                )
            )
        else:
            rows.append("- `" + name + "` • " + str(info))
    if sem.get("limitations"):
        rows.append("- Limits • " + str(sem["limitations"]))
    rows.append("")
(root / "docs/OPERATIONS.md").write_text("\n".join(rows) + "\n", encoding="utf8")
