from collections import Counter
from copy import deepcopy
from math import cos, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from amt.common import AssetError, json_write
from amt.composition import expand_parts
from amt.composition_geometry import primitive
from amt.geometry import rotation_xyz
from amt.project import build
from amt.quality import audit


def _shape():
    polygon = [[-.12, -.085], [.12, -.085], [.12, .085], [-.12, .085]]
    circular = [[.1*cos(-2.526+i*tau/16), .1*sin(-2.526+i*tau/16)] for i in range(16)]
    return dict(shape='loft', outline=polygon,
                sections=[dict(y=0, socket='start'), dict(y=.20, crease=True, slot='trim'),
                          dict(y=.50, outline=circular, socket='tip')])


def _assert_closed(test, mesh, euler):
    vertices, weld = np.unique(mesh.positions.round(9), axis=0, return_inverse=True)
    edges = Counter()
    for a,b,c in weld[mesh.triangles]:
        edges.update([(a,b),(b,c),(c,a)])
    test.assertTrue(all(c==1 and edges[b,a]==1 for (a,b),c in edges.items()))
    test.assertEqual(len(vertices)-len(edges)//2+len(mesh.triangles),euler)


class ArtisticModelingTests(unittest.TestCase):
    def test_loft_aligns_different_corner_counts_and_windings(self):
        spec = _shape()
        q = primitive(spec)
        m = q.mesh
        _assert_closed(self, m, 2)
        for label, outline in [('bottom',spec['outline']),('top',spec['sections'][-1]['outline'])]:
            points = m.positions[m.triangles[q.slots==label]][:,:,[0,2]].reshape(-1,2)
            for p in outline:
                self.assertLess(float(np.min(np.linalg.norm(points-p,axis=1))),1e-8)
        reverse = deepcopy(spec)
        old = reverse['sections'][-1]['outline']
        reverse['sections'][-1]['outline'] = [old[0],*reversed(old[1:])]
        np.testing.assert_allclose(primitive(reverse).mesh.positions,m.positions)

    def test_curved_hollow_morph_stays_manifold_and_meets_inner_planes(self):
        spec = _shape()
        spec.update(wall_m=.006,corner_cut=.28,steps=12)
        flat = primitive(spec)
        mesh = flat.mesh
        # The curved fixture is checked independently of its guide's rotation.
        def wall_at(y, labels):
            triangles = mesh.triangles[np.isin(flat.slots, labels)]
            positions = mesh.positions[np.unique(triangles)]
            return np.unique(positions[np.isclose(positions[:,1],y)][:,[0,2]].round(11),axis=0)
        for height in (0., .20, .50):
            outer = wall_at(height,['side','trim'])
            inside = wall_at(height,['inner'])
            order = np.argsort(np.arctan2(outer[:,1]-outer[:,1].mean(),outer[:,0]-outer[:,0].mean()))
            outer = outer[order]
            edge = np.roll(outer,-1,axis=0)-outer
            inward = np.stack([-edge[:,1],edge[:,0]],axis=1)/np.linalg.norm(edge,axis=1)[:,None]
            self.assertGreaterEqual(float(np.min(inside@inward.T-np.sum(outer*inward,axis=1))), .006-1e-7)
        spec['path'] = {'points':[[0,0,0],[.15,.17,.04],[.30,.3,.04],[.41,.4,0]]}
        q = primitive(spec)
        _assert_closed(self,q.mesh,0)
        np.testing.assert_allclose(q.sockets['tip']['position'],[.41,.4,0],atol=1e-8)
        rotation = rotation_xyz(q.sockets['tip']['rotation'])
        top = q.mesh.normals[q.mesh.triangles[q.slots=='top']]
        np.testing.assert_allclose(top.reshape(-1,3), np.broadcast_to(rotation[:,1],(top.size//3,3)))

    def test_intentional_crease_splits_normals_but_preserves_uv(self):
        spec = dict(shape='loft', outline=_shape()['outline'], interpolation='linear',
                    steps=1, sections=[dict(y=0),dict(y=.2,crease=True),dict(y=.4,scale=[.5,.5])])
        mesh = primitive(spec).mesh
        mask = np.all(np.isclose(mesh.positions,[-.12,.2,-.085]),axis=1)
        self.assertEqual(len(np.unique(mesh.uv[mask],axis=0)),2)  # two outline faces
        self.assertEqual(len(np.unique(mesh.normals[mask].round(9),axis=0)),4)  # two wall segments
        _assert_closed(self,mesh,2)

    def test_rejects_concave_changing_profile_and_degenerate_guide(self):
        spec = _shape()
        spec['sections'][-1]['outline'] = [[0,0],[1,0],[.4,.4],[1,1],[0,1]]
        with self.assertRaisesRegex(AssetError,'convex profiles'):
            primitive(spec)
        with self.assertRaisesRegex(AssetError,'distinct endpoints'):
            primitive({**_shape(),'path':{'points':[[0,0,0],[0,.2,0],[0,0,0]]}})

    def test_curve_pattern_offsets_and_orientation(self):
        path = [[.2,.1,0],[.35,.2,.04],[.60,.31,.06]]
        pattern = {'mode':'path','count':5,'points':path,'reference':[0,0,1]}
        part = {'name':'pin','definition':'pin','repeat':pattern}
        transforms = expand_parts([part])
        np.testing.assert_allclose(transforms['pin'][1][:3,3],path[0])
        np.testing.assert_allclose(transforms['pin_4'][1][:3,3],path[-1])
        for _, matrix in transforms.values():
            self.assertAlmostEqual(float(np.linalg.det(matrix[:3,:3])),1)
        plain = expand_parts([{**part,'repeat':{**pattern,'orient':False},'position':[0,0,.03]}])
        np.testing.assert_allclose(plain['pin'][1][:3,3],[.2,.1,.03])
        np.testing.assert_allclose(plain['pin'][1][:3,:3],np.eye(3))

    def test_export_build_attaches_part_to_guide_aligned_socket(self):
        geometry = _shape()
        geometry['path'] = {'points':[[0,0,0],[.09,.24,.05],[.21,.43,.09]]}
        tip = dict(geometry=dict(shape='box',size=[.08,.04,.06],bevel=.012),
                   sockets={'mate':{'position':[0,-.02,0]}})
        params = dict(origin='authored', definitions={'shaft':{'geometry':geometry,'slots':{'trim':'paint'}},'tip':tip},
                      parts=[{'name':'shaft','definition':'shaft'},
                             {'name':'tip','definition':'tip','attach':{'part':'shaft','socket':'tip','own_socket':'mate'}}],
                      checks=[{'kind':'socket_distance','a':['shaft','tip'],'b':['tip','mate'],'maximum':0.}])
        with TemporaryDirectory() as work:
            folder=Path(work)
            request=folder/'request.json'
            json_write(request,{'schema':1,'assets':[{'id':'join','kind':'model.compose','params':params}]})
            out=folder/'build'
            meta=build(request,out)['assets'][0]['metadata']['composition']
            self.assertEqual(audit(out)['summary'],{'pass':1,'review':0,'error':0})
            self.assertTrue(meta['checks'][0]['passed'])
            frames=meta['socket_frames']
            np.testing.assert_allclose(frames['shaft']['tip']['rotation_xyzw'],frames['tip']['mate']['rotation_xyzw'])


if __name__ == '__main__':
    unittest.main()
