"""Build structural evidence for every Python entry without executing any generator."""

import ast, re

details = {
    "geometry.box": dict(
        axes="XYZ, Y up",
        units="size, bevel and tile_m in metres",
        shape="Mesh positions/normals N×3, UV N×2, triangle indices F×3",
        mutates=[],
    ),
    "particles.simulate": dict(
        axes="XYZ, caller frame",
        units="seconds, Hz, m, m/s",
        mutates=["p"],
        sampling="Snapshots at frame starts, terminal time excluded. Empty list if record=False.",
        extract={"particle_frame": "result[0][i]", "event_stream": "result[1]"},
    ),
    "particles.advance": dict(mutates=["p"], units="seconds, metres"),
    "fracture.split": dict(
        axes="source XYZ",
        units="metres, seconds",
        mutates=[],
        extract={"piece": "result[0] or result[1]", "event_stream": "result[2]"},
        requires="Closed outward mesh. Match rest frame and face order.",
    ),
    "fracture.transfer": dict(
        axes="shared rest XYZ",
        units="metres",
        mutates=[],
        extract={"piece": "result[i][0]", "face_attributes": "result[i][1]"},
        requires="Identical indexed topology and consistent seam displacement. Interior defaults to tetrahedral interpolation.",
    ),
    "fracture.deform": dict(
        axes="mesh-local XYZ",
        units="metres",
        mutates=[],
        extract={"mesh": "result[0]", "weights": "result[1] displacement lengths"},
    ),
    "fracture.propagate": dict(
        mutates=["support.damage"],
        units="same load units as bond capacities",
        requires="Loads keyed by node, unsupported groups excluded",
    ),
    "fracture.stress": dict(
        mutates=[],
        units="relative bond utilization",
        requires="Anchored graph, unsupported groups reported separately",
    ),
    "fracture.Support.load": dict(
        mutates=["self.damage"], units="seconds, load in capacity units"
    ),
    "fracture.combine": dict(
        shape="N×3",
        units="matching vector units",
        axes="XYZ in common frame",
        mutates=[],
    ),
    "acoustics.timeline": dict(
        shape="N or N×2",
        units="48 kHz, s, Hz, dBFS",
        mutates=[],
        sampling="2048 samples Hann, hop 480, reference in relative time",
    ),
    "audio_graph.render_graph": dict(
        shape="named mono signals",
        units="48 kHz, seconds",
        extract={"signal": "result[output_name]", "named_signals": "result"},
        determinism="Fix seed and input buffers",
    ),
    "foley.Sound.mix": dict(shape="N mono", units="48 kHz", mutates=[]),
    "data_core.Field.sample": dict(
        axes="points_axes reordered to field.axes",
        units="field.unit",
        shape="grid axes first, optional components last",
        sampling="nearest boundary by default",
        mutates=[],
    ),
    "fluid_motion.simulate_pool": dict(
        units="extent in metres, duration in seconds",
        requires="Grid size 2..256. Frame count 2..64. Artistic conservative height transport.",
    ),
    "fluid_surface.surface_frame": dict(
        shape="n×n RGB maps, RGBA color, scalar ripple",
        sampling="phase modulo 1 except pool",
        channels="masks R foam G crust B emission",
    ),
    "godot.convert": dict(
        shape="...×3, two 4×4 affine matrices",
        axes="local-to-world column transforms, XYZ",
        mutates=[],
    ),
    "godot.check_pack": dict(
        requires="Trusted PCK and local Godot 4 executable",
        effects="isolated temporary Godot project and child process",
    ),
    "incremental.update": dict(
        mutates=["cache"], requires="Pure builders. Version changes are explicit."
    ),
    "volume.Volume.edit": dict(mutates=["self"], units="metres", axes="XYZ"),
    "volume.Volume.pop_dirty": dict(mutates=["self._dirty"]),
    "lookdev.assembly": dict(
        units="metres and pixels", axes="views point from centre to camera", mutates=[]
    ),
    "layout.on": dict(axes="Y up", units="metres"),
}
for method in ("add", "gain", "remove", "decay"):
    details["foley.Sound." + method] = dict(mutates=["self.layers"], units="48 kHz")
families = {
    "foley.Sound.mix": "foley_sound:signal",
    "foley.Sound": "named_signals:foley_sound",
    "foley.Body": "material:body",
    "atelier.Selection": "mesh:selection",
    "audio.load": "wav_file:signal",
    "audio.normalize": "signal:signal",
    "geometry_review.triangles": "gltf_document gltf_binary:array",
    "material_fields.periodic_noise": "number:scalar_map",
    "particles.ParticleSet.alive": "particles:mask",
    "particles.ParticleSet.age": "particles:times",
    "fluid_surface.u8": "array:array",
    "geometry.Mesh.validate": "mesh:mesh",
    "acoustics.timeline": "signal wav_file:audio_report",
    "godot.preflight": "bridge:export_report",
    "godot.check_pack": "bridge asset_file:export_report",
}
for method in ("add", "gain", "remove", "decay"):
    families["foley.Sound." + method] = "foley_sound:foley_sound"


def enrich(root, g):
    for path in (root / "amt").glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf8"))
        nodes = {
            n.lineno: n
            for n in ast.walk(tree)
            if isinstance(n, (ast.ClassDef, ast.FunctionDef))
        }
        for key, c in g["operation_contracts"].items():
            if key.split(".")[0] != path.stem:
                continue
            row = g["python"][key]
            node = nodes[int(row["source"].split(":")[-1])]
            facts = {
                "scope": c.get("scope", "python"),
                "mutates": "not_declared",
                "parameters": {
                    x["name"]: {k: v for k, v in x.items() if k != "name"}
                    for x in row["parameters"]
                },
            }
            if key in families:
                a, b = families[key].split(":")
                c.update(inputs=a.split(), outputs=b.split())
            adapters = g["source_inventory"][key].get("recipe_adapters")
            if adapters:
                facts["recipes"] = adapters
            if isinstance(node, ast.FunctionDef):

                class Evidence(ast.NodeVisitor):
                    def visit_FunctionDef(self, n):
                        pass

                    def visit_ClassDef(self, n):
                        pass

                    def visit_Return(self, n):
                        val = n.value
                        if isinstance(val, ast.Dict):
                            shape = "keys " + ", ".join(
                                ast.unparse(k) for k in val.keys if k
                            )
                        elif isinstance(val, ast.Tuple):
                            shape = "tuple " + str(len(val.elts))
                        elif isinstance(val, ast.Call):
                            shape = "call " + ast.unparse(val.func)[:90]
                        elif isinstance(val, ast.Name):
                            shape = "name " + val.id
                        else:
                            shape = type(val).__name__
                        if shape not in returns:
                            returns.append(shape[:180])

                    def visit_Call(self, n):
                        fn = ast.unparse(n.func)
                        if (
                            fn in ("integer", "number", "vec")
                            and n.args
                            and isinstance(n.args[0], ast.Name)
                            and n.args[0].id in facts["parameters"]
                        ):
                            p = facts["parameters"][n.args[0].id]
                            p["validator"] = ast.unparse(n)[:180]
                            for tag, expr in zip(
                                ("min", "max"), n.args[3 if fn == "vec" else 2 :]
                            ):
                                if isinstance(expr, ast.Constant) and isinstance(
                                    expr.value, (float, int)
                                ):
                                    p.setdefault("bounds", {})[tag] = expr.value
                            if (
                                fn == "vec"
                                and len(n.args) > 1
                                and isinstance(n.args[1], ast.Constant)
                            ):
                                p["length"] = n.args[1].value
                        if (
                            fn == "require"
                            and len(n.args) > 1
                            and isinstance(n.args[1], ast.Constant)
                        ):
                            checks.append(str(n.args[1].value))
                        self.generic_visit(n)

                returns = []
                checks = []
                for stmt in node.body:
                    Evidence().visit(stmt)
                # Enforce only direct literal guards on unmodified inputs.
                untouched = set(facts["parameters"])
                for stmt in node.body:
                    for part in ast.walk(stmt):
                        if isinstance(part, ast.Name) and isinstance(
                            part.ctx, ast.Store
                        ):
                            untouched.discard(part.id)
                    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                        call = stmt.value
                        if ast.unparse(call.func) == "require" and call.args:
                            cond = call.args[0]
                            if (
                                isinstance(cond, ast.Compare)
                                and len(cond.ops) == 1
                                and isinstance(cond.ops[0], ast.In)
                                and isinstance(cond.left, ast.Name)
                                and cond.left.id in untouched
                            ):
                                values = cond.comparators[0]
                                if (
                                    isinstance(values, (ast.List, ast.Tuple, ast.Set))
                                    and values.elts
                                    and all(
                                        isinstance(e, ast.Constant)
                                        and isinstance(e.value, str)
                                        for e in values.elts
                                    )
                                ):
                                    facts["parameters"][cond.left.id]["choices"] = [
                                        e.value for e in values.elts
                                    ]
                    if isinstance(
                        stmt, (ast.Expr, ast.Assign, ast.Return)
                    ) and isinstance(stmt.value, ast.Call):
                        call = stmt.value
                        fn = ast.unparse(call.func)
                        if (
                            fn in ("integer", "number")
                            and call.args
                            and isinstance(call.args[0], ast.Name)
                            and call.args[0].id in facts["parameters"]
                        ):
                            facts["parameters"][call.args[0].id]["scalar_type"] = fn
                facts["return_evidence"] = returns[:5]
                if checks:
                    facts["checks"] = list(dict.fromkeys(checks))[:6]
                if any(ast.unparse(x) == "property" for x in node.decorator_list):
                    facts["access"] = "property"
            else:
                facts["access"] = "constructor"
            facts.update(details.get(key, {}))
            from contracts import deepen

            deepen(key, node, c, facts, row)
            if adapters:
                facts["author_via"] = ["recipe." + x for x in adapters]
            facts["purpose"] = c["purpose"]
            facts["preflight"] = (
                "diagnostics.validate(" + repr("amt." + key) + ", params)"
            )
            c["semantics"] = facts
            if c.get("scope") == "internal":
                c["return_contract"] = (
                    "Implementation helper. Source return evidence: "
                    + ", ".join(
                        facts.get("return_evidence", [])
                        or [facts.get("access", "undeclared")]
                    )
                )
                c["compatibility"] = (
                    "Check the linked implementation and caller context. No stable public adapter assumed."
                )
            for k, info in facts["parameters"].items():
                if c["parameter_contracts"][k].startswith("See " + key):
                    c["parameter_contracts"][k] = info.get(
                        "validator",
                        k
                        + " ("
                        + info["kind"]
                        + ", "
                        + ("required" if info["required"] else "optional")
                        + ")",
                    )
