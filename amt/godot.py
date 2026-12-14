"""Non-destructive export preflight and optional isolated PCK inspection."""

from pathlib import Path
import configparser, fnmatch, json, subprocess, tempfile, shutil
import numpy as np
from .common import require, sha, json_read
from .integration import verify_bridge


def convert(values, source, target, kind="point"):
    """Convert XYZ points, vectors or inverse-transpose normals between two local-to-world affine matrices."""
    v = np.asarray(values, float)
    a, b = np.asarray(source, float), np.asarray(target, float)
    require(
        v.shape[-1:] == (3,)
        and np.isfinite(v).all()
        and kind in ("point", "vector", "normal"),
        "Invalid XYZ input or kind",
    )
    for frame in [a, b]:
        require(
            frame.shape == (4, 4)
            and np.isfinite(frame).all()
            and np.allclose(frame[3], [0, 0, 0, 1])
            and abs(np.linalg.det(frame)) > 1e-12,
            "Invalid affine matrix",
        )
    m = np.linalg.solve(b, a)
    if kind == "normal":
        result = v @ np.linalg.inv(m[:3, :3])
        length = np.linalg.norm(result, axis=-1, keepdims=True)
        require(np.all(length > 0), "Zero normal")
        return result / length
    return v @ m[:3, :3].T + (m[:3, 3] if kind == "point" else 0)


def _required(project, directory):
    root = Path(directory).resolve()
    prefix = root.relative_to(Path(project).resolve())
    verify_bridge(root)
    m = json_read(root / "bridge.json")
    require(m["target"] == "godot", "Expected a Godot bridge")
    names = ["bridge.json", m["helper"], *m.get("auxiliary", {}), *m["payloads"]]
    if "runtime" in m:
        names.append(m["runtime"]["path"])
    return {(prefix / name).as_posix(): sha(root / name) for name in names}


def preflight(project, directory, preset=None):
    """Check Bridge integrity and estimate export coverage without editing Godot presets."""
    files = _required(project, directory)
    config = configparser.ConfigParser(
        interpolation=None, strict=False, allow_no_value=True
    )
    config.read(Path(project) / "export_presets.cfg", encoding="utf-8-sig")
    entries = [
        s for s in config.sections() if s.startswith("preset.") and s.count(".") == 1
    ]
    matches = [
        config[s]
        for s in entries
        if preset is None or config[s].get("name", "").strip('"') == preset
    ]
    require(len(matches) == 1, "Specify exactly one export preset by name")
    cfg = matches[0]

    def match(field, name):
        return any(
            fnmatch.fnmatchcase(name, p.strip().removeprefix("res://"))
            for p in cfg.get(field, "").strip('"').split(",")
            if p.strip()
        )

    issues = {}
    for name in files:
        if match("exclude_filter", name):
            issues[name] = "excluded"
        elif not match("include_filter", name):
            if cfg.get("export_filter", "").strip('"') != "all_resources":
                issues[name] = "selection_unverified"
            elif not Path(project, name + ".import").exists() and Path(
                name
            ).suffix not in (
                ".gd",
                ".gdshaderinc",
                ".gdshader",
                ".tres",
                ".res",
                ".json",
            ):
                issues[name] = "add_include"
    return dict(
        ok=not issues,
        checked=len(files),
        issues=issues,
        include=[k for k, v in issues.items() if v != "excluded"],
        stage="preset",
    )


_PROBE = """extends SceneTree
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var expected: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	if not ProjectSettings.load_resource_pack(args[0]):
		quit(2)
		return
	var issues := {}
	for name in expected:
		var path: String = "res://" + name
		if FileAccess.file_exists(path):
			if FileAccess.get_sha256(path) != expected[name]: issues[name]="changed"
			continue
		var metadata := ConfigFile.new()
		var found := false
		for suffix in [".import",".remap"]:
			if not FileAccess.file_exists(path+suffix): continue
			if metadata.load(path+suffix)!=OK or not metadata.has_section("remap"): continue
			for key in metadata.get_section_keys("remap"):
				if key=="path" or key.begins_with("path."):
					var dest: String = metadata.get_value("remap",key,"")
					if dest.begins_with("res://") and FileAccess.file_exists(dest): found=true
		if not found: issues[name]="missing"
	print("AMT_PACK ",JSON.stringify(issues))
	quit()
"""


def check_pack(project, directory, pack, *, godot="godot"):
    """Mount a trusted PCK in an empty headless project. Check direct hashes or imported resource targets."""
    files = _required(project, directory)
    exe = shutil.which(str(godot))
    require(exe and Path(pack).is_file(), "Need Godot and an existing PCK")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "project.godot").write_text("config_version=5\n")
        (root / "scan.gd").write_text(_PROBE)
        (root / "expected.json").write_text(json.dumps(files))
        run = subprocess.run(
            [
                str(Path(exe).resolve()),
                "--headless",
                "--path",
                tmp,
                "-s",
                "scan.gd",
                "--",
                str(Path(pack).resolve()),
                str(root / "expected.json"),
            ],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=90,
        )
        rows = [s[9:] for s in run.stdout.splitlines() if s.startswith("AMT_PACK ")]
        require(
            run.returncode == 0 and len(rows) == 1,
            "Godot pack inspection failed: " + run.stderr[-480:],
        )
        issues = json.loads(rows[0])
        return dict(ok=not issues, checked=len(files), issues=issues, stage="pack")


def assembly(parts, *, parents=None, transforms=None, materials=None):
    """Prepare a named Godot hierarchy with shared Mesh resources, local affine transforms and optional PBR bindings."""
    from graphlib import TopologicalSorter
    from .common import vec, number
    from .geometry import Mesh

    parents, transforms, materials = [
        {} if x is None else x for x in (parents, transforms, materials)
    ]
    require(
        parts
        and all(
            isinstance(k, str) and k and not set(k) & set('.:@/"%\\') and k.strip() == k
            for k in parts
        ),
        "Invalid Godot node name",
    )
    require(
        all(set(x) <= parts.keys() for x in (parents, transforms, materials))
        and set(parents.values()) <= parts.keys(),
        "Unknown part",
    )
    nodes = []
    library = {}
    seen = {}
    for k in TopologicalSorter(
        {k: [parents[k]] if k in parents else [] for k in parts}
    ).static_order():
        m = parts[k]
        require(isinstance(m, Mesh), "Expected Mesh")
        if id(m) not in seen:
            library[k] = m.validate()
            seen[id(m)] = k
        mat = materials.get(k, {})
        require(
            isinstance(mat, dict)
            and set(mat) <= {"color", "roughness", "metallic", "emission"},
            "Invalid material binding",
        )
        for prop, val in mat.items():
            if prop in ("color", "emission"):
                vec(val, 3, prop, 0, 1)
            else:
                number(val, prop, 0, 1)
        x = np.asarray(transforms.get(k, np.eye(4)), float)
        require(
            x.shape == (4, 4)
            and np.isfinite(x).all()
            and np.allclose(x[3], [0, 0, 0, 1])
            and abs(np.linalg.det(x[:3, :3])) > 1e-10,
            "Invalid local transform",
        )
        nodes.append(
            dict(
                name=k,
                parent=parents.get(k, ""),
                mesh=seen[id(m)],
                matrix=x[:3].flatten().tolist(),
                material=mat,
            )
        )
    return dict(kind="assembly", nodes=nodes, meshes=library)


def publish(
    directory,
    *,
    parts=None,
    parents=None,
    transforms=None,
    materials=None,
    forces=None,
    grid=None,
    cache=None,
    extra=None
):
    """Export a Godot Bridge bundle from meshes, a portable force, a ZYX vector field, particle cache and named extras."""
    from . import runtime
    from .forces import field, shader
    from .data_core import Field

    data = {}
    if parts is not None:
        data["assembly"] = assembly(
            parts, parents=parents, transforms=transforms, materials=materials
        )
    else:
        require(not any((parents, transforms, materials)), "Missing parts")
    if forces is not None:
        data["forces"] = field(*forces["terms"])
        data["shader"] = shader(data["forces"])
    if grid is not None:
        require(
            isinstance(grid, Field)
            and grid.axes == ("z", "y", "x")
            and grid.values.ndim == 4
            and grid.values.shape[-1] == 3,
            "Expected ZYX × 3 Field",
        )
        data["grid"] = grid
    if cache is not None:
        record = (
            runtime._validate(cache)
            if isinstance(cache, dict)
            else runtime.particles(cache)
        )
        require(
            len(record["times"])
            and record["position"].shape == (len(record["id"]), 3)
            and np.all(np.diff(record["times"].astype("f4")) > 0),
            "Invalid positions or float32 frame times",
        )
        data["cache"] = record
    if extra is not None:
        require(
            isinstance(extra, dict) and not data.keys() & extra.keys(),
            "Duplicate or invalid extra data",
        )
        data.update(extra)
    require(data, "Empty bundle")
    return runtime.export(directory, data, target="godot")
