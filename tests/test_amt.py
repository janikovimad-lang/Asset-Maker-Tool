import json, os, zipfile, shutil
from pathlib import Path
import numpy as np
import pytest
from PIL import Image, ImageDraw
from scipy.io import wavfile
from amt import geometry as g
from amt.common import AssetError, sha
from amt.project import build, plan, verify, package
from amt.glb import inspect, read
from amt.registry import recipes, available
from amt.blender_backend import author, render
ROOT = Path(__file__).resolve().parents[1]

def spec(path, assets):
    p = path / 'project.json'
    p.write_text(json.dumps({'schema': 1, 'assets': assets}))
    return p

def asset(id, kind, params, **more):
    return dict(id=id, kind=kind, params=params, **more)

@pytest.mark.parametrize('mesh', [g.box([1, 2, 3]), g.box([1, 2, 3], 0.1), g.cylinder(0.3, 0.8), g.lathe([(0, 0), (0.2, 0), (0.2, 0.8), (0.15, 0.8), (0.15, 0.1), (0, 0.1)]), g.pipe([[0, 0, 0], [1, 0, 0], [1, 0, 1], [1, 1, 1]], 0.1, 0.01, 0.2)])
def test_geometry(mesh):
    mesh.validate()
    assert len(mesh.triangles) > 0

def test_invalid_geometry():
    with pytest.raises(AssetError):
        g.box([1, 1, 1], 0.6)
    with pytest.raises(AssetError):
        g.pipe([[0, 0, 0], [1, 0, 0], [0, 0, 0]], 0.1, 0.01, 0.2)

def test_catalogue():
    r = recipes()
    assert r
    assert all((x.summary and x.params for x in r.values()))

def test_plan_errors(tmp_path):
    a = asset('A', 'model.prop', {'style': 'crate'}, depends=['B'])
    b = asset('B', 'model.prop', {'style': 'barrel'}, depends=['A'])
    with pytest.raises(AssetError, match='cycle'):
        plan(spec(tmp_path, [a, b]))
    with pytest.raises(AssetError, match='Missing dependency'):
        plan(spec(tmp_path, [a]))
    with pytest.raises(AssetError, match='Duplicate'):
        plan(spec(tmp_path, [a, a]))
    with pytest.raises(AssetError):
        plan(spec(tmp_path, [asset('../x', 'model.prop', {})]))
    with pytest.raises(AssetError):
        plan(spec(tmp_path, [asset('a', 'unknown', {})]))

def test_workshop_and_determinism(tmp_path):
    a = build(ROOT / 'examples/workshop.json', tmp_path / 'a')
    b = build(ROOT / 'examples/workshop.json', tmp_path / 'b')
    assert a == b
    assert verify(tmp_path / 'a')['assets'] == 14
    model = next((x for x in a['assets'] if x['id'] == 'crate'))
    m = model['metadata']
    assert m['bounds']['min'][1] == 0
    assert m['collider_suggestion']['center'][1] == pytest.approx(0.225)
    assert model['bytes'] < 200000
    assert m['metrics']['scene_triangles'] > m['metrics']['triangles']
    assert m['metrics']['images'] == 3
    for x in a['assets']:
        m = x['metadata']
        if m['type'] == 'model':
            bounds = m['metrics']['bounds']
            assert np.allclose([bounds['min'], bounds['max']], [m['bounds']['min'], m['bounds']['max']], atol=1e-06)
    pack = package(tmp_path / 'a', tmp_path / 'selected.zip', ['crate', 'metal_hit'])
    assert pack['bytes'] < 400000
    with zipfile.ZipFile(tmp_path / 'selected.zip') as z:
        assert z.testzip() is None
        assert not any(('/oak/' in n for n in z.namelist()))
        assert {a['id'] for a in json.loads(z.read('manifest.json'))['assets']} == {'crate', 'metal_hit'}
    with pytest.raises(AssetError, match='exists'):
        build(ROOT / 'examples/workshop.json', tmp_path / 'a')
    (tmp_path / 'a/assets/crate/model.glb').write_bytes(b'bad')
    with pytest.raises(AssetError, match='Integrity'):
        verify(tmp_path / 'a')

def test_budget_and_atomic_failure(tmp_path):
    with pytest.raises(AssetError, match='byte budget'):
        build(spec(tmp_path, [asset('x', 'model.prop', {'style': 'crate'}, budget={'max_bytes': 1})]), tmp_path / 'out')
    assert not (tmp_path / 'out').exists() and (not list(tmp_path.glob('.amt-*')))
    with pytest.raises(AssetError, match='Unknown fields'):
        build(spec(tmp_path, [asset('x', 'model.prop', {'style': 'crate', 'typo': 3})]), tmp_path / 'out')
    with pytest.raises(AssetError, match='not declared'):
        build(spec(tmp_path, [asset('m', 'material.procedural', {'color': [0.3, 0.3, 0.3]}), asset('x', 'model.prop', {'style': 'crate', 'material': 'm'})]), tmp_path / 'out')

def test_source_recipes(tmp_path):
    image = Image.new('RGBA', (80, 40), (20, 110, 220, 0))
    ImageDraw.Draw(image).ellipse((10, 5, 60, 35), fill=(255, 180, 50, 255))
    image.save(tmp_path / 'color.png')
    image.save(tmp_path / 'frame.png')
    Image.new('L', (80, 40), 120).save(tmp_path / 'height.png')
    Image.new('RGB', (80, 40), (127, 127, 255)).save(tmp_path / 'normal.png')
    t = np.arange(22050) / 22050
    wavfile.write(tmp_path / 'take.wav', 22050, np.int16(np.sin(t * 2 * np.pi * 220) * 12000))
    (tmp_path / 'mesh.json').write_text(json.dumps({'positions': [[0, 0, 0], [0, 0, 1], [1, 0, 0]], 'triangles': [[0, 1, 2]], 'uv': [[0, 0], [0, 1], [1, 0]]}))
    a = [asset('pbr', 'material.pbr', {'basecolor': 'color.png', 'roughness': 0.4, 'metallic': 0.8, 'normal': 'normal.png', 'license': 'fixture', 'size': 64, 'alpha_mode': 'MASK'}), asset('sprite', 'image.sprite', {'source': 'color.png', 'license': 'fixture'}), asset('atlas', 'image.atlas', {'sources': {'one': 'color.png', 'two': 'frame.png'}, 'license': 'fixture'}), asset('frames', 'vfx.flipbook', {'sources': ['color.png', 'frame.png'], 'license': 'fixture', 'loop': True}), asset('wav', 'audio.prepare', {'sources': ['take.wav'], 'license': 'fixture', 'loop_crossfade_ms': 25}), asset('mesh', 'model.mesh', {'source': 'mesh.json', 'license': 'fixture'}), asset('terrain', 'model.terrain', {'source': 'height.png', 'license': 'fixture', 'size': [2, 4], 'height': 3, 'resolution': 9})]
    result = build(spec(tmp_path, a), tmp_path / 'out')
    by = {x['id']: x['metadata'] for x in result['assets']}
    assert by['pbr']['size'] == [64, 32]
    assert by['pbr']['alpha_mode'] == 'MASK'
    orm = np.asarray(Image.open(tmp_path / 'out/assets/pbr/orm.png'))
    assert tuple(orm[0, 0]) == (255, 102, 204)
    assert by['frames']['loop']
    assert by['wav']['takes'][0]['duration_s'] == pytest.approx(0.975)
    assert by['wav']['takes'][0]['seam_jump'] < 0.1
    assert by['terrain']['metrics']['triangles'] == 128
    assert by['mesh']['metrics']['triangles'] == 1
    assert len(by['atlas']['sprites']) == 2
    shutil.copyfile(tmp_path / 'out/assets/mesh/model.glb', tmp_path / 'original.glb')
    result = build(spec(tmp_path, [asset('imported', 'model.import', {'source': 'original.glb', 'license': 'fixture'})]), tmp_path / 'imported')
    assert sha(tmp_path / 'original.glb') == sha(tmp_path / 'imported/assets/imported/model.glb')
    with pytest.raises(AssetError, match='Skinned mesh'):
        build(spec(tmp_path, [asset('character', 'character.prepare', {'source': 'original.glb', 'license': 'fixture'})]), tmp_path / 'bad')
    with pytest.raises(AssetError, match='Path outside'):
        build(spec(tmp_path, [asset('sprite', 'image.sprite', {'source': '../outside.png', 'license': 'fixture'})]), tmp_path / 'bad')

def test_glb_corruption(tmp_path):
    p = tmp_path / 'x.glb'
    p.write_bytes(b'not glb')
    with pytest.raises(AssetError):
        inspect(p)

@pytest.mark.skipif(not available('trimesh'), reason='optional independent mesh reader')
def test_independent_glb_import(tmp_path):
    import trimesh
    build(ROOT / 'examples/workshop.json', tmp_path / 'out')
    for p in (tmp_path / 'out/assets').glob('*/model.glb'):
        scene = trimesh.load(p, force='scene', process=False)
        meta = json.loads((p.parent / 'asset.json').read_text())
        assert np.allclose(scene.bounds, [meta['bounds']['min'], meta['bounds']['max']], atol=1e-06)

@pytest.mark.skipif(not available('cadquery'), reason='optional CAD backend')
def test_step(tmp_path):
    import cadquery as cq
    cq.exporters.export(cq.Workplane('XY').box(100, 50, 25), str(tmp_path / 'solid.step'))
    m = build(spec(tmp_path, [asset('cad', 'model.step', {'source': 'solid.step', 'license': 'fixture', 'units': 'mm'})]), tmp_path / 'out')['assets'][0]['metadata']
    assert np.allclose(sorted(m['bounds']['size']), [0.025, 0.05, 0.1])
    assert m['bounds']['min'][1] == pytest.approx(0)

@pytest.mark.skipif(not available('blender_executable'), reason='optional Blender backend')
def test_blender_author_and_blend(tmp_path):
    result = author(ROOT / 'examples/custom_blender.py', tmp_path / 'valve.glb')
    assert result['metrics']['triangles'] > 100
    from amt.blender_backend import executable, run
    script = tmp_path / 'make.py'
    script.write_text("import bpy,sys\nbpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--')+1])\n")
    run([executable(), '--background', '--factory-startup', '--python-exit-code', '1', '--python', script, '--', tmp_path / 'cube.blend'])
    m = build(spec(tmp_path, [asset('cube', 'model.blend', {'source': 'cube.blend', 'license': 'fixture'})]), tmp_path / 'out')['assets'][0]['metadata']
    assert m['metrics']['triangles'] == 12

@pytest.mark.skipif(not available('blender_executable'), reason='optional Blender backend')
def test_character_roundtrip(tmp_path):
    result = author(ROOT / 'examples/custom_robot.py', tmp_path / 'robot.glb')
    assert result['metrics']['skinned']
    assert 'wave' in result['metrics']['clips']
    assert result['metrics']['skins'] > 0
    m = build(spec(tmp_path, [asset('robot', 'character.prepare', {'source': 'robot.glb', 'license': 'original fixture', 'required_clips': ['wave']})]), tmp_path / 'out')['assets'][0]['metadata']
    assert m['metrics']['skinned']
    assert sha(tmp_path / 'robot.glb') == sha(tmp_path / 'out/assets/robot/model.glb')
    with pytest.raises(AssetError, match='Required animation'):
        build(spec(tmp_path, [asset('robot', 'character.prepare', {'source': 'robot.glb', 'license': 'fixture', 'required_clips': ['missing']})]), tmp_path / 'bad')
