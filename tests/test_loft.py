"""Contract, geometry and export checks for section lofts."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from amt.common import AssetError, json_write
from amt.composition_geometry import primitive
from amt.glb import read
from amt.project import build
from amt.quality import audit


def _shape():
    return {
        'shape': 'loft',
        'outline': [[-.13, -.09], [.13, -.09], [.13, .09], [-.13, .09]],
        'sections': [
            {'y': 0, 'slot': 'foot'},
            {'y': .13, 'scale': [.8, .9], 'offset': [.06, -.03]},
            {'y': .4, 'scale': [.45, .6], 'offset': [.14, .04],
             'rotation': 30, 'socket': 'dock'},
        ],
        'corner_cut': .27,
    }


class LoftTests(unittest.TestCase):
    def test_closed_geometry_sharp_and_rounded(self):
        for rounded in (0, .27):
            with self.subTest(rounded=rounded):
                q = _shape()
                q['corner_cut'] = rounded
                surface = primitive(q)
                mesh = surface.mesh
                _, weld = np.unique(mesh.positions.round(9), axis=0, return_inverse=True)
                directed = Counter()
                for a, b, c in weld[mesh.triangles]:
                    directed.update([(a, b), (b, c), (c, a)])
                self.assertTrue(all(count == 1 and directed[b, a] == 1
                                    for (a, b), count in directed.items()))
                self.assertEqual(set(surface.slots), {'foot', 'side', 'top', 'bottom'})
                self.assertEqual(len(surface.slots), len(mesh.triangles))
                for label, direction in [('bottom', -1), ('top', 1)]:
                    normals = mesh.normals[mesh.triangles[surface.slots == label]]
                    self.assertTrue(np.all(normals == [0, direction, 0]))
                rounded_again = primitive(q)
                np.testing.assert_array_equal(mesh.positions, rounded_again.mesh.positions)

    def test_invalid_input_reports_clear_contract(self):
        for field, value, message in [
            ('outline', [[0, 0], [1, 0], [1, 0], [0, 1]], 'polygon'),
            ('sections', [{'y': 0}, {'y': 0}], 'must increase'),
            ('sections', [{'y': 0}, {'y': 1, 'slot': 'unused'}], 'Final loft section'),
            ('sections', [{'y': 0, 'socket': 'dock'}, {'y': 1, 'socket': 'Dock'}], 'Duplicate loft'),
            ('sections', [{'y': 0, 'scale': [1, 0]}, {'y': 1}], 'minimum'),
            ('corner_cut', .5, 'maximum'),
        ]:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(AssetError, message):
                primitive({**_shape(), field: value})

    def test_sharp_outline_and_smooth_outline_have_different_seam_normals(self):
        for cut in (0, .27):
            q = _shape()
            q['corner_cut'] = cut
            mesh = primitive(q).mesh
            target = mesh.positions[0]
            seam = np.all(mesh.positions == target, axis=1) & (abs(mesh.normals[:, 1]) < .99)
            self.assertEqual(int(seam.sum()), 2)
            self.assertEqual(bool(np.allclose(mesh.normals[seam][0], mesh.normals[seam][1])), cut > 0)

    def test_concave_outline_and_linear_twist(self):
        q = _shape()
        q.update(outline=[[0, 0], [.2, 0], [.2, .08], [.08, .08], [.08, .15], [0, .15]],
                 interpolation='linear', steps=1)
        q['sections'][-1]['rotation'] = 120
        m = primitive(q).mesh
        self.assertGreater(len(np.unique(m.positions[:, 1])), len(q['sections']))

    def test_exported_socket_follows_section_and_preserves_regions(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            p = {
                'origin': 'authored',
                'materials': {'trim': {'name': 'Trim', 'color': [.5, .2, .07, 1], 'metallic': .8}},
                'definitions': {
                    'body': {'geometry': _shape(), 'slots': {'foot': 'trim'}},
                    'cap': {'geometry': {'shape': 'box', 'size': [.1, .02, .1]},
                            'sockets': {'plug': {'position': [0, -.01, 0]}}},
                },
                'parts': [
                    {'name': 'body', 'definition': 'body'},
                    {'name': 'cap', 'definition': 'cap',
                     'attach': {'part': 'body', 'socket': 'dock', 'own_socket': 'plug'}},
                ],
                'checks': [{'kind': 'socket_distance', 'a': ['body', 'dock'],
                            'b': ['cap', 'plug'], 'maximum': 0}],
            }
            for i, patch in enumerate(({}, {'y': .52, 'offset': [-.1, .04], 'rotation': -40})):
                case = deepcopy(p)
                section = case['definitions']['body']['geometry']['sections'][-1]
                section.update(patch)
                manifest = folder / 'authoring.json'
                json_write(manifest, {'schema': 1, 'assets': [
                    {'id': 'assembly', 'kind': 'model.compose', 'params': case}
                ]})
                output = folder / str(i)
                successful = build(manifest, output)['assets'][0]['metadata']['composition']
                self.assertEqual(audit(output)['summary'], {'pass': 1, 'review': 0, 'error': 0})
                sockets = successful['socket_frames']
                self.assertEqual(sockets['body']['dock']['position'],
                                 [section['offset'][0], section['y'], section['offset'][1]])
                np.testing.assert_allclose(sockets['body']['dock']['position'],
                                           sockets['cap']['plug']['position'], atol=1e-12)
                np.testing.assert_allclose(sockets['body']['dock']['rotation_xyzw'],
                                           sockets['cap']['plug']['rotation_xyzw'], atol=1e-12)
                doc, _ = read(output / 'assets/assembly/model.glb')
                slots = successful['parts']['body']['material_slots']
                self.assertNotEqual(slots['foot'], slots['side'])
                self.assertEqual(doc['materials'][slots['foot']]['name'], 'Trim')


if __name__ == '__main__':
    unittest.main()
