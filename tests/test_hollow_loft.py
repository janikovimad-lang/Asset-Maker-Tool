"""Geometry, wall dimensions and real GLB export tests for hollow lofts."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from amt.character_assets import accessor
from amt.common import AssetError, json_write
from amt.composition_geometry import primitive
from amt.glb import read
from amt.project import build
from amt.quality import audit


def _spec():
    return {
        'shape': 'loft',
        'outline': [[-.14, -.11], [.14, -.11], [.14, .11], [-.14, .11]],
        'wall_m': .014,
        'sections': [
            {'y': 0, 'slot': 'collar'},
            {'y': .18, 'scale': [.88, .81], 'offset': [.017, .015], 'rotation': 18},
            {'y': .39, 'scale': [.77, .85], 'offset': [.045, .023], 'rotation': 32,
             'wall_m': .010, 'socket': 'mouth'},
        ],
    }


class HollowLoftTests(unittest.TestCase):
    def test_closed_shell_has_open_bore_and_consistent_winding(self):
        for rounding in (0, .28):
            with self.subTest(rounding=rounding):
                surface = primitive({**_spec(), 'corner_cut': rounding})
                mesh = surface.mesh
                vertices, weld = np.unique(mesh.positions.round(9), axis=0, return_inverse=True)
                edges = Counter()
                for a, b, c in weld[mesh.triangles]:
                    edges.update([(a, b), (b, c), (c, a)])
                self.assertTrue(all(c == 1 and edges[b, a] == 1 for (a, b), c in edges.items()))
                # A hollow closed shell has genus one, unlike a capped solid.
                self.assertEqual(len(vertices) - len(edges)//2 + len(mesh.triangles), 0)
                for label, center in [('bottom', [0, 0]), ('top', [.045, .023])]:
                    pr = mesh.positions[mesh.triangles[surface.slots == label]][:, :, [0, 2]]
                    sides = np.roll(pr, -1, axis=1) - pr
                    local = np.asarray(center) - pr
                    cross = sides[:, :, 0] * local[:, :, 1] - sides[:, :, 1] * local[:, :, 0]
                    self.assertFalse(np.any(np.all(cross >= 0, axis=1) | np.all(cross <= 0, axis=1)))

    def test_thickness_is_metric_after_nonuniform_scale_and_twist(self):
        spec = _spec()
        surface = primitive(spec)
        mesh = surface.mesh
        for label, section, thickness in [('bottom', spec['sections'][0], .014),
                                          ('top', spec['sections'][-1], .010)]:
            p = np.unique(mesh.positions[mesh.triangles[surface.slots == label]].reshape(-1, 3), axis=0)
            theta = np.deg2rad(section.get('rotation', 0))
            c, s = np.cos(theta), np.sin(theta)
            local = (p[:, [0, 2]] - section.get('offset', [0, 0])) @ np.array([[c, s], [-s, c]])
            x = np.unique(np.abs(local[:, 0]).round(9))
            z = np.unique(np.abs(local[:, 1]).round(9))
            self.assertEqual(len(x), 2)
            self.assertEqual(len(z), 2)
            self.assertAlmostEqual(x[1] - x[0], thickness)
            self.assertAlmostEqual(z[1] - z[0], thickness)

    def test_inner_normals_face_into_the_bore(self):
        spec = _spec()
        spec['sections'] = [{'y': 0}, {'y': .2}]
        surface = primitive(spec)
        mesh = surface.mesh
        inner = mesh.triangles[surface.slots == 'inner']
        self.assertTrue(np.all(np.sum(mesh.positions[inner] * mesh.normals[inner], axis=2) < 0))

    def test_invalid_wall_and_collapsed_or_concave_contour(self):
        base = _spec()
        for value, expected in [(0, 'minimum'), (.20, 'collapses')]:
            with self.subTest(value=value), self.assertRaisesRegex(AssetError, expected):
                primitive({**base, 'wall_m': value})
        with self.assertRaisesRegex(AssetError, 'requires geometry.wall_m'):
            primitive({k: v for k, v in base.items() if k != 'wall_m'})
        with self.assertRaisesRegex(AssetError, 'requires a convex outline'):
            primitive({**base, 'outline': [[0, 0], [.2, 0], [.2, .08], [.08, .08], [.08, .15], [0, .15]]})
        with self.assertRaisesRegex(AssetError, 'collapses'):
            primitive({**base, 'corner_cut': .02, 'corner_segments': 7})

    def test_export_preserves_roles_and_does_not_change_loft_socket(self):
        spec = _spec()
        materials = {
            'interior': {'name': 'Interior', 'color': [.81, .78, .65, 1], 'roughness': .5},
            'edge': {'name': 'Mouth', 'color': [.22, .37, .34, 1], 'roughness': .3},
        }
        definition = {'geometry': spec, 'slots': {'inner': 'interior', 'top': 'edge'}}
        request = {'schema': 1, 'assets': [{
            'id': 'shell',
            'kind': 'model.compose',
            'params': {'origin': 'authored', 'materials': materials,
                       'definitions': {'shell': definition}, 'parts': [{'name': 'body', 'definition': 'shell'}]},
        }]}
        with TemporaryDirectory() as work:
            folder = Path(work)
            source = folder / 'source.json'
            json_write(source, request)
            output = folder / 'release'
            result = build(source, output)['assets'][0]['metadata']['composition']
            self.assertEqual(audit(output)['summary'], {'pass': 1, 'review': 0, 'error': 0})
            doc, blob = read(output / 'assets/shell/model.glb')
            slots = result['parts']['body']['material_slots']
            prims = doc['meshes'][0]['primitives']
            for slot, named in [('inner', 'Interior'), ('top', 'Mouth')]:
                idx = slots[slot]
                prim = next(q for q in prims if q['material'] == idx)
                self.assertGreater(accessor(doc, blob, prim['indices']).size, 0)
                self.assertEqual(doc['materials'][idx]['name'], named)
            self.assertEqual(result['socket_frames']['body']['mouth']['position'], [.045, .39, .023])


if __name__ == '__main__':
    unittest.main()
