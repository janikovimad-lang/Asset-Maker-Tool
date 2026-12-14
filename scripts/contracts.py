"""Reviewed transport and validation bindings. Kept separate from AST evidence."""

import ast
from amt.audio_synthesis import PROFILES

operations = {
    "runtime.multiplatform": (
        "runtime_data:platform_manifest",
        "runtime.multiplatform",
        "platforms",
        "runtime.multiplatform(directory, data, targets=('godot','webgpu'))",
        "Fresh directory. Each target has its own binary. Shader compilation belongs to the host.",
    ),
    "relations.arrange": (
        "mesh:assembly",
        "godot.publish(parts=result)",
        "assembly",
        "r.arrange(parts, rules)",
        "Rerun after changing dimensions. One constraint per part and axis.",
    ),
    "relations.joint": (
        "mesh:joint_report",
        "runtime.export extra report",
        "joint",
        "r.joint(a, b, protected_volume=cavity)",
        "Closed outward meshes. Directed penetration uses finite probes.",
    ),
    "relations.trim": (
        "mesh:mesh",
        "gd.make_mesh",
        "mesh",
        "r.trim(mesh,[0,0,0],[1,0,0])",
        "Closed convex solid, plane must cross its interior.",
    ),
    "forces.field": (
        ":force_expression",
        "gd.acceleration",
        "bundle",
        "f.field(dict(kind='uniform', strength=-9.81))",
        "Sum of 1..64 local terms. Radial falloff uses distance, vortex uses distance to axis.",
    ),
    "forces.evaluate": (
        "force_expression positions:accelerations",
        "gd.acceleration",
        "array",
        "f.evaluate(spec, [[0,0,0]])",
        "Finite N×3 XYZ, same frame as the force.",
    ),
    "forces.bake": (
        "force_expression:vector_field",
        "gd.vector_texture",
        "field",
        "f.bake(spec, [-1]*3, [1]*3, [16]*3)",
        "Inclusive box. Shape XYZ, output ZYX×3, components XYZ.",
    ),
    "forces.shader": (
        "force_expression:shader_source",
        "godot.publish shader",
        "shader",
        "f.shader(spec, 'godot')",
        "Insert function once in Godot, GLSL or WGSL source.",
    ),
    "forces.cache": (
        "force_expression positions:particle_cache",
        "gd.particle_player",
        "cache",
        "f.cache(spec, [[0,0,0]], [0,0,0], 1)",
        "Fixed population. Samples at frame starts, terminal time excluded.",
    ),
    "godot.assembly": (
        "mesh:godot_assembly",
        "gd.make_assembly",
        "bundle",
        "godot.assembly(parts)",
        "Parents use node IDs. Transforms are local column transforms.",
    ),
    "godot.publish": (
        "mesh force_expression particle_cache vector_field:bridge_report",
        "gd.read_runtime",
        "bridge",
        "godot.publish('out', parts=parts)",
        "Fresh directory. Use preflight then check_pack on a trusted export.",
    ),
}
families = {
    "mesh": "XYZ metres, Y up. positions/normals N×3, UV N×2, faces F×3 zero-based. Flip winding once for Godot.",
    "piece": "Closed Mesh with per-face material slots and cut IDs.",
    "positions": "N×3 XYZ points, preserve shared frame.",
    "field": "Samples in Field.axes order with origin at sample 0, explicit spacing and unit.",
    "vector_field": "Grid with trailing components. Inspect axes and unit before sampling.",
    "signal": "AMT audio at 48000 samples/s. Check channel count and full scale before mixing.",
    "foley_sound": "Named mono layers at 48 kHz. Mix before measuring headroom.",
    "event_stream": "Events with time in seconds. Check ordering and event-specific payload.",
    "selection": "Indices bound to the selected mesh topology. Rebuild after topology edits.",
    "box": "Layout bounds in world XYZ metres. Flush face contacts allowed.",
    "particles": "ParticleSet with position and velocity N×3. Lifetime in seconds.",
    "particle_cache": "Frame times in seconds and N+1 offsets. Preserve IDs across population changes.",
    "asset_entry": "Build-context result. Check declared output roles and file references before delivery.",
    "surface": "Linear color and scalar channels. Height in metres when present.",
    "force_expression": "Local XYZ, m/s². Same origin and axes for expression, grid and particles.",
}
parameters = dict(
    data="Named runtime values, including arrays, meshes and sounds",
    targets="Nonempty unique list or tuple of godot, javascript, webgl, webgpu",
    force="Optional forces.field expression stored under force and emitted as shader code on GPU targets",
    rules="Ordered relation dictionaries with op, axis and named references",
    direction="XYZ insertion direction from source towards target",
    penetration_max="Maximum sampled insertion in metres",
    protected_volume="Closed outward Mesh occupying the forbidden interior",
    wall_min="Required clearance to protected volume in metres",
    allowed_faces="Target face indices or Selection",
    mode="required, optional or forbidden contact",
    terms="One or more force dictionaries as positional arguments",
    spec="Portable expression from forces.field",
    positions="N×3 initial positions in metres",
    velocities="Initial XYZ velocity or N×3 in m/s",
    low="XYZ lower bound in metres",
    high="XYZ upper bound in metres",
    shape="XYZ counts, each 2..1024",
    language="godot, glsl or wgsl",
    parents="Child name to parent name",
    transforms="Node to local 4×4 affine transform",
    materials="Per-node sRGB color, roughness, metallic and emission",
    grid="Field with dimensions Z,Y,X,3",
    cache="Packed particle channels or list of snapshots",
    extra="Additional named runtime objects",
    forces="Portable acceleration expression",
    parts="Name to Mesh mapping",
    duration="Seconds",
    fps="Samples per second",
    substeps="Integration steps per frame",
    point="XYZ point on cutting plane",
    normal="Positive side to retain",
    source="Source Mesh",
    target="Target Mesh",
    points="N×3 XYZ in metres",
    tolerance="Contact tolerance in metres",
    directory="New export directory",
)


def deepen(key, node, c, facts, row):
    params = facts["parameters"]
    facts.update(
        call=key.rsplit(".", 1)[0] + "." + row["signature"],
        diagnostics="diagnostics.validate + inspect",
        bridge="inspect runtime.export compatibility before packaging",
        required=[
            k for k, p in params.items() if p["required"] and k not in ("self", "cls")
        ],
    )
    facts["families"] = {
        t: families[t]
        for t in dict.fromkeys(c["inputs"] + c["outputs"])
        if t in families
    }
    if "seed" in params:
        facts["randomness"] = (
            "Explicit seed argument. Preserve inputs and backend versions for replay."
        )
    if isinstance(node, ast.FunctionDef):
        calls = []
        checks = []
        writes = []
        returns = []

        class Visitor(ast.NodeVisitor):
            def visit_FunctionDef(self, n):
                pass

            def visit_ClassDef(self, n):
                pass

            def visit_Return(self, n):
                if n.value:
                    returns.append(ast.unparse(n.value)[:180])

            def visit_Call(self, n):
                name = ast.unparse(n.func)
                if name == "require" and n.args:
                    checks.append(ast.unparse(n.args[0])[:160])
                if name.startswith("self.") or "." in name:
                    calls.append(name[:80])
                if isinstance(n.func, ast.Attribute) and n.func.attr in (
                    "append",
                    "extend",
                    "update",
                    "clear",
                    "pop",
                    "add",
                    "write",
                    "write_text",
                    "save",
                    "fill",
                ):
                    self.write(n.func.value)
                self.generic_visit(n)

            def write(self, target):
                root = target
                while isinstance(root, (ast.Subscript, ast.Attribute)):
                    root = root.value
                if isinstance(root, ast.Name) and root.id in params:
                    writes.append(ast.unparse(target)[:100])

            def visit_Assign(self, n):
                for t in n.targets:
                    if isinstance(t, (ast.Subscript, ast.Attribute)):
                        self.write(t)
                self.generic_visit(n)

            def visit_AugAssign(self, n):
                self.write(n.target)
                self.generic_visit(n)

        v = Visitor()
        for stmt in node.body:
            v.visit(stmt)
        facts["source_evidence"] = {
            k: list(dict.fromkeys(val))[:5]
            for k, val in [
                ("conditions", checks),
                ("returns", returns),
                ("possible_writes", writes),
                ("calls", calls),
            ]
            if val
        }
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if arg.annotation and arg.arg in params:
                params[arg.arg]["annotation"] = ast.unparse(arg.annotation)
        if node.returns:
            facts["return_annotation"] = ast.unparse(node.returns)
    if key in (
        "foley.Body",
        "foley.body",
        "foley.contact",
        "foley.from_field",
        "audio_synthesis.modal_hit",
    ):
        facts["profiles"] = list(PROFILES)
        facts["bridge"] = "runtime.export Sound then gd.audio_stream"
    if key in operations:
        io, bridge, diag, example, limits = operations[key]
        facts.update(
            bridge=bridge,
            diagnostics=diag,
            example=example,
            limitations=limits,
            mutates=[],
            units="metres, seconds, XYZ",
        )
        if key in ("godot.publish", "runtime.multiplatform"):
            facts["writes"] = "new directory"
        c["compatibility"] = limits
        c["return_contract"] = io.split(":")[1] + " • " + limits
        for k in params:
            c["parameter_contracts"][k] = parameters[k]

    if key == "relations.joint":
        c["intent_priority"] = 25
    if key == "forces.field":
        params["terms"]["required"] = True
        facts["required"] = ["terms"]
    units = {
        "duration": "s",
        "fps": "Hz",
        "time": "s",
        "seconds": "s",
        "frequency_hz": "Hz",
        "offset_s": "s",
        "sample_rate": "Hz",
        "rate_hz": "Hz",
        "angle_degrees": "degrees",
    }
    for k, entry in params.items():
        if k in units and (
            k not in ("time", "duration")
            or any(
                t in key
                for t in (
                    "audio",
                    "foley",
                    "particle",
                    "events",
                    "forces",
                    "animation",
                    "fluid",
                    "vfx",
                )
            )
        ):
            entry["unit_hint"] = units[k]
        entry["meaning"] = c["parameter_contracts"][k]
