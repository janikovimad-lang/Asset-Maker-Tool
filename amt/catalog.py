"""Versioned, offline AI-facing recipe documentation. No runtime dependencies."""
from functools import lru_cache
from importlib.resources import files
import json
from copy import deepcopy
from .common import require

@lru_cache(maxsize=1)
def _catalog():
    return json.loads(files('amt').joinpath('recipe_catalog.json').read_text(encoding='utf-8'))

def guide(kind):
    require(kind in _catalog(), f'Unknown recipe: {kind}')
    return deepcopy(_catalog()[kind])

def catalog(prefix=None):
    return {k:deepcopy(v) for k,v in _catalog().items() if not prefix or k.startswith(prefix)}

def parameter_issues(kind, params):
    """Structural only. Receptor-specific values and local files remain build-time checks."""
    entry=guide(kind); expected=entry['parameters']; keys=set(params)
    issues=[f'Unknown parameter: {x}' for x in sorted(keys-set(expected))]
    issues += [f'Missing required parameter: {x}' for x,v in expected.items() if v['required'] and x not in keys]
    if {'source','asset'} <= set(expected):
        if ('source' in keys)==('asset' in keys): issues.append('Choose exactly one source or asset')
        if 'source' in keys and not (isinstance(params.get('license'),str) and params['license'].strip()): issues.append('Local source requires license')
        if 'asset' in keys and keys & {'license','credit'}: issues.append('Dependency provenance is inherited; omit license/credit')
    if kind=='animation.retarget':
        if ('motion_source' in keys)==('motion_asset' in keys): issues.append('Choose exactly one motion_source or motion_asset')
        if 'motion_source' in keys and not (isinstance(params.get('motion_license'),str) and params['motion_license'].strip()): issues.append('Local motion requires motion_license')
        if 'motion_asset' in keys and 'motion_license' in keys: issues.append('Motion dependency provenance is inherited')
    if kind=='material.pbr' and {'normal','height'}<=keys: issues.append('Choose normal or height, not both')
    if kind=='material.photo' and params.get('height_from_luminance') and 'height_source' in keys: issues.append('Choose supplied or inferred height')
    if kind=='vfx.flipbook' and params.get('sources') is not None and not (isinstance(params.get('license'),str) and params['license'].strip()): issues.append('External frames require license')
    if kind=='fluid.compose':
        mode=params.get('mode');
        if mode not in ('channel','fall','jet','pool'):issues.append('Choose channel, fall, jet or pool')
        elif ('pool' in keys)!=(mode=='pool') or ('path' in keys)!=(mode!='pool'):issues.append('Choose matching path or pool configuration')
    if kind=='audio.compress' and params.get('format','flac')=='flac' and keys & {'quality','min_snr_db'}: issues.append('FLAC does not accept lossy quality parameters')
    return issues
