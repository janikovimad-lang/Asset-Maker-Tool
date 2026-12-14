"""Non-destructive GLB intake: preserve authored rigs, animation and material data."""
import shutil
from .common import Recipe, fields, require, sha
from .glb import inspect

def prepare(ctx, p):
    fields(p, ('source', 'license', 'credit', 'required_clips', 'require_skin'), ('source', 'license'))
    path = ctx.input(p['source'])
    require(path.suffix.lower() == '.glb', 'Only self-contained GLB accepted')
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    m = inspect(path)
    clips = p.get('required_clips', [])
    require(isinstance(clips, list) and all((isinstance(x, str) for x in clips)), 'required_clips must be strings')
    require(set(clips) <= set(m['clips']), 'Required animation clips missing')
    require(not p.get('require_skin', False) or (m['skins'] > 0 and m['skinned']), 'Skinned mesh and skin required')
    shutil.copyfile(path, ctx.output / 'model.glb')
    return {'type': 'model', 'file': 'model.glb', 'units': 'm (glTF convention; actual scale not independently certified)', 'up': '+Y', 'origin': 'preserved', 'metrics': m, 'bounds': m['bounds'], 'rest_pose_only': True, 'provenance': {'license': p['license'], 'credit': p.get('credit', ''), 'file': p['source'], 'sha256': sha(path)}, 'limitations': ['Preserved bytes; no retargeting, visual approval or full glTF conformance certification.']}

def character(ctx, p):
    require('require_skin' not in p, 'Skin is mandatory for character.prepare')
    return prepare(ctx, {**p, 'require_skin': True})
RECIPES = [Recipe('model.import', 'Preserve self-contained GLB and inspect structure; no destructive re-export.', {'source': 'local GLB', 'license': 'required', 'credit': 'optional', 'required_clips': 'list', 'require_skin': 'bool'}, prepare), Recipe('character.prepare', 'Preserve existing skinned GLB with requested clips.', {'source': 'local skinned GLB', 'license': 'required', 'credit': 'optional', 'required_clips': 'list'}, character)]
