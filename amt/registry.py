"""Explicit recipe registry; feature modules are independently discoverable."""
from importlib import import_module
from dataclasses import replace
from .common import require
MODULES = ('materials', 'models', 'images', 'audio', 'importers', 'cad', 'blender_backend', 'custom_mesh', 'surfaces', 'hard_surface', 'effect_art', 'sound_design', 'organic', 'advanced_models', 'modeling_backend', 'detail_surfaces', 'material_composite', 'texture_channels', 'material_bake', 'vfx_volume', 'vfx_artwork', 'vfx_import', 'vfx_mesh', 'audio_authoring', 'nature', 'character_assets', 'robot_assets', 'rigging', 'animation_tools', 'animation_ik', 'asset_optimize', 'composition', 'solid_modeling', 'universal_material', 'material_optimize', 'organic_authoring', 'effect_composition', 'vfx_optimize', 'audio_composition', 'hierarchical_rig', 'motion_authoring', 'fluid_authoring')

# Preserve shorthand descriptions, but expose literal manifest field names as well.
PARAMETER_NOTES = {
    'material.pbr': {'height':'optional height PNG (instead of normal)', 'normal_strength':'0..100 for height conversion', 'alpha_cutoff':'0..1 for MASK', 'credit':'optional attribution'},
    'audio.prepare': {'credit':'optional attribution'},
    'model.step': {'credit':'optional attribution'},
    'animation.bake': {'start':'required seconds', 'end':'required seconds'},
    'animation.retarget': {'motion_source':'local GLB', 'motion_asset':'declared motion dependency (instead of motion_source)'},
}
LOCAL_OR_DEP = {'rig.bind','animation.author','animation.bake','animation.retarget','animation.ik','model.optimize','animation.reduce'}

def recipes():
    result = {}
    for module in MODULES:
        for recipe in import_module('.' + module, __package__).RECIPES:
            require(recipe.name not in result, f'Duplicate recipe {recipe.name}')
            params = {**recipe.params, **PARAMETER_NOTES.get(recipe.name, {})}
            if recipe.name in LOCAL_OR_DEP:
                params.update(source='local GLB; mutually exclusive with asset', asset='declared GLB dependency; mutually exclusive with source', license='required for local source', credit='optional local attribution')
            result[recipe.name] = replace(recipe, params=params)
    return result

def available(name):
    if name == 'ffmpeg_executable':
        import shutil
        return shutil.which('ffmpeg') is not None
    if name == 'blender_executable':
        import os, shutil
        from pathlib import Path
        value = os.environ.get('AMT_BLENDER') or shutil.which('blender')
        return bool(value and Path(value).expanduser().is_file())
    from importlib.util import find_spec
    return find_spec(name) is not None
