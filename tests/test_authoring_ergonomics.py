"""Regression coverage for pre-build diagnostics and consumer-visible output."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import unittest
from unittest.mock import patch

from PIL import Image

from amt.authoring import AssetBundle
from amt.common import AssetError, json_read
from amt.delivery import deliver, preflight
from amt.project import ProjectDocument
from amt.target_optimization import optimize_target


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples' / 'handoff.json'


class PreflightTests(unittest.TestCase):
    def test_expanded_geometry_exceeds_existing_limit_without_baking(self):
        trunk = {'name': 'trunk', 'kind': 'sweep', 'path': [[0, 0, 0], [0, 1, 0]],
                 'profile': [[0, .1, .1], [1, .04, .04]], 'steps': 8, 'sides': 8}
        leaf = {'kind': 'ribbon', 'path': [[0, 0, 0], [.2, 0, 0]], 'profile': [[0, .01], [1, .02]],
                'steps': 8, 'across': 2, 'attach': {'parent': 'trunk'},
                'repeat': {'count': 9, 'range': [.1, .9]}}
        recipe = {'id': 'tree', 'kind': 'model.organic',
                  'params': {'parts': [trunk, *[dict(leaf, name=f'leaf_{i}') for i in range(29)]]}}
        with patch('amt.organic_authoring.sweep', side_effect=AssertionError('unexpected bake')):
            report = preflight(ProjectDocument(ROOT, {'schema': 1, 'assets': [recipe]}))
        node = report['build_order'][0]
        self.assertFalse(report['ready'])
        self.assertEqual(node['estimates']['expanded_parts'], 262)
        self.assertEqual(node['estimates']['input_triangles_all_lods'], 144 + 261 * 32)
        self.assertEqual(node['diagnostics'][0]['path'], 'params.budget.max_parts')

    def test_lattice_failure_unknown_field_cycle_and_valid_resolution(self):
        data = json_read(EXAMPLE)
        mat = data['assets'][0]
        mat['params'].update(size=512)
        mat['params']['fields'].update(grain={'kind': 'noise', 'scale_m': .001},
                                      cycle={'kind': 'invert', 'field': 'cycle'})
        mat['params']['layers'] = [{'surface': {'roughness': .5}, 'mask': 'unknown'}]
        def checked():
            return preflight(ProjectDocument(ROOT, {'schema': 1, 'assets': [mat]}))
        with patch('amt.universal_material.evaluate_fields', side_effect=AssertionError('unexpected bake')):
            report = checked()
            diagnostics = report['build_order'][0]['diagnostics']
            self.assertEqual({d['path'] for d in diagnostics},
                             {'params.fields.grain.scale_m', 'params.fields.cycle', 'params.layers[0].mask'})
            mat['params']['fields'].pop('cycle')
            mat['params'].pop('layers')
            mat['params']['fields']['grain']['scale_m'] = .004
            good = checked()
        self.assertTrue(good['ready'])
        lattice = good['build_order'][0]['estimates']['lattices']['grain']
        self.assertEqual(lattice['texels_per_cell'], [4.096, 4.096])


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.first = deliver(EXAMPLE, cls.root / 'one')
        cls.bundle = AssetBundle(cls.root / 'one' / 'build')

    def test_height_frame_and_clip_are_decoded_from_tracked_files(self):
        result = self.bundle.contract('basin_cache', role='height', frame=2, texel=(24, 24))
        self.assertEqual(result['schema'], 1)
        role, texel = result['roles']['height'], result['texel']
        path = self.bundle.file('basin_cache', role['file'])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), role['sha256'])
        self.assertEqual(role['bits_per_channel'], 16)
        with Image.open(path) as image:
            q = image.getpixel(tuple(texel['atlas_xy_px']))
        self.assertAlmostEqual(q * role['scale'] / 65535, texel['metres'])
        emission = self.bundle.contract('lumen_burst', role='emission', frame=3, texel=(22, 23))
        x = emission['texel']['unorm'][0]
        expected = x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4
        self.assertAlmostEqual(emission['texel']['linear_rgb'][0], expected)
        self.assertEqual(self.bundle.contract('motion', role='model', clip='wave')['clip']['duration_s'], 2)
        self.assertEqual(self.bundle.contract('metal_contact')['roles']['take_1']['sample_rate_hz'], 48000)

    def test_verified_bundle_rejects_damaged_file(self):
        path = self.bundle.file('finish', 'height.png')
        source = path.read_bytes()
        try:
            path.write_bytes(source + b'changed')
            with self.assertRaisesRegex(AssetError, 'Integrity mismatch'):
                self.bundle.contract('finish', role='height')
        finally:
            path.write_bytes(source)

    def test_profile_is_outside_reproducible_package(self):
        second = deliver(EXAMPLE, self.root / 'two')
        self.assertEqual(self.first['package']['sha256'], second['package']['sha256'])
        self.assertEqual(self.first['build_profile'][0]['reason'], 'fresh_build')
        self.assertGreater(self.first['build_profile'][0]['seconds'], 0)

    def test_byte_goal_preserves_geometry_and_motion(self):
        path = self.bundle.file('motion')
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        result = optimize_target(path, self.root / 'optimized', goal='bytes', license='AMT example')
        source, compact = result['candidates']
        self.assertEqual(compact['status'], 'measured')
        self.assertLessEqual(compact['metrics']['bytes'], source['metrics']['bytes'])
        for key in ('triangles', 'unique_triangles', 'node_primitive_references', 'joints', 'animation_keys'):
            self.assertEqual(compact['metrics'][key], source['metrics'][key])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)


if __name__ == '__main__':
    unittest.main()
