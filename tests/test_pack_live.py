"""Optional end-to-end verification with a local Godot 4 editor."""

import subprocess
import shutil
import numpy as np
import pytest
from amt import godot, runtime


@pytest.mark.skipif(not shutil.which("godot"), reason="Godot editor unavailable")
def test_exported_bridge(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    bridge = project / "bridge"
    runtime.export(bridge, {"v": np.ones(3)}, target="godot")
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Test"\n'
    )
    (project / "test.gd").write_text("""
extends SceneTree
const B = preload("res://bridge/amt_bridge.gd")
func _init():
	var source := Transform3D(Basis.from_scale(Vector3(2,1,1)),Vector3.RIGHT)
	var target := Transform3D.IDENTITY
	assert(B.convert_frame(Vector3.RIGHT, source,target) == Vector3(3,0,0))
	assert(B.convert_frame(Vector3.RIGHT,source,target,"vector") == Vector3(2,0,0))
	assert(B.convert_frame(Vector3(1,1,0),source,target,"normal").is_equal_approx(Vector3(1,2,0).normalized()))
	print("frames OK")
	quit()
""")

    def run(*args):
        p = subprocess.run(
            ["godot", "--headless", *args],
            cwd=project,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert not p.returncode and "ERROR:" not in p.stderr, p.stdout + p.stderr
        return p.stdout

    run("--editor", "--import")
    assert "frames OK" in run("-s", "test.gd")
    for excluded in ("", "bridge/runtime.bin"):
        (project / "export_presets.cfg").write_text(f"""[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=true
export_filter="all_resources"
include_filter="bridge/runtime.bin,bridge/bridge.json,bridge/amt_bridge.gdshaderinc"
exclude_filter="{excluded}"
[preset.0.options]
binary_format/architecture="x86_64"
""")
        pack = tmp_path / ("bad.pck" if excluded else "good.pck")
        run("--export-pack", "Windows Desktop", str(pack))
        assert godot.preflight(project, bridge)["issues"] == (
            {excluded: "excluded"} if excluded else {}
        )
        assert godot.check_pack(project, bridge, pack)["issues"] == (
            {excluded: "missing"} if excluded else {}
        )
