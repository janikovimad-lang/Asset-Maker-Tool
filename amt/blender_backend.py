"""Optional external Blender process, not bundled and never downloaded implicitly."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from .common import require, fields, Recipe, sha, integer
from .glb import inspect
from .publication import fresh_preview, publish_file

def executable(explicit=None):
    value = explicit or os.environ.get('AMT_BLENDER') or shutil.which('blender')
    require(value, 'Blender unavailable; set AMT_BLENDER to a local Blender executable')
    path = Path(value).expanduser().resolve()
    require(path.is_file(), 'Blender executable not found')
    return path

def run(command, timeout=240):
    try:
        result = subprocess.run([str(x) for x in command], capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as e:
        raise ValueError(f'Blender timed out after {timeout}s') from e
    require(result.returncode == 0, f'Blender failed ({result.returncode}): {(result.stderr + result.stdout)[-5000:]}')
    return result.stdout[-3000:]

def bridge():
    return Path(__file__).with_name('blender_bridge.py')

def build(ctx, p):
    fields(p, ('source', 'license', 'credit', 'objects', 'animations'), ('source', 'license'))
    path = ctx.input(p['source'])
    require(path.suffix.lower() == '.blend', 'BLEND file required')
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    import json
    objects = p.get('objects', [])
    require(isinstance(objects, list) and all((isinstance(x, str) for x in objects)), 'objects must be names')
    animations = p.get('animations', True)
    require(isinstance(animations, bool), 'animations must be boolean')
    target = ctx.output / 'model.glb'
    run([executable(), '--background', '--factory-startup', '--disable-autoexec', path, '--python-exit-code', '1', '--python', bridge(), '--', 'export', target, json.dumps(objects), json.dumps(animations)])
    metrics = inspect(target)
    return {'type': 'model', 'file': 'model.glb', 'units': 'm (Blender export; authored scale retained)', 'up': '+Y', 'origin': 'preserved', 'metrics': metrics, 'bounds': metrics['bounds'], 'rest_pose_only': True, 'provenance': {'file': p['source'], 'sha256': sha(path), 'license': p['license'], 'credit': p.get('credit', '')}, 'limitations': ['Pack source textures into the BLEND or keep their paths accessible. Material conversion follows Blender glTF exporter; procedural shader graphs must be baked separately.']}

def render(source, target, blender=None, resolution=720, samples=24):
    source = Path(source).resolve()
    target = fresh_preview(target)
    require(source.is_file() and source.suffix.lower() == '.glb', 'GLB input required')
    require(target.suffix.lower() == '.png', 'New PNG path required')
    inspect(source)
    resolution = integer(resolution, "resolution", 128, 2048)
    samples = integer(samples, "samples", 1, 256)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.amt-render-',dir=target.parent) as td:
        staged = Path(td)/'preview.png'
        log = run([executable(blender), '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '--python', bridge(), '--', 'render', source, staged, resolution, samples])
        require(staged.is_file(), 'Blender produced no render')
        from PIL import Image
        with Image.open(staged) as im: im.verify()
        publish_file(staged,target)
    return {'path': str(target), 'renderer': 'Blender Cycles CPU studio preview; not target engine approval', 'resolution': resolution, 'samples': samples, 'denoising_fallback': 'AMT_DENOISE_FALLBACK' in log}

def author(script, target, blender=None):
    script = Path(script).resolve()
    target = Path(target).resolve()
    require(script.is_file() and script.suffix == '.py', 'Python script required')
    require(not target.exists() and target.suffix.lower() == '.glb', 'New GLB output path required')
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        run([executable(blender), '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '--python', script, '--', target])
        require(target.is_file(), 'Author script did not create its GLB')
        return {'path': str(target), 'metrics': inspect(target)}
    except Exception:
        if target.is_file():
            target.unlink()
        raise
RECIPES = [Recipe('model.blend', 'Optional local Blender export of authored BLEND, preserving compatible material, rig and animation data.', {'source': 'local BLEND', 'license': 'required', 'objects': 'optional object names incl. needed parents/armature', 'animations': 'bool', 'credit': 'optional'}, build, ('blender_executable',))]
