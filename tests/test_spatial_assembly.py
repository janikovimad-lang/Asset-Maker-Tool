"""Regression cases for authored attachment and actual mesh measurements."""
from copy import deepcopy
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from amt.assembly_clearance import _mesh_distance
from amt.assembly_surface import _Surface, _project
from amt.common import AssetError, json_write
from amt.composition import expand_parts
from amt.composition_geometry import primitive
from amt.project import build
from amt.quality import audit


def _request():
    points=[[-.34,.9,.13],[.28,.9,-.08]]
    assets=[{'id':'plate','kind':'model.compose','params':{
        'origin':'authored','definitions':{'body':{'geometry':{'shape':'box','size':[1,.24,1]}}},
        'parts':[{'name':'plate_shape','definition':'body','position':[0,.09,0]}]}}]
    definition={'geometry':{'shape':'asset','asset':'plate'}}
    marker={'geometry':{'shape':'box','size':[.06,.08,.05]},'sockets':{'foot':{'position':[0,-.04,0]}}}
    for origin in ('ground','center','authored'):
        assets.append({'id':origin,'kind':'model.compose','depends':['plate'],'params':{
            'origin':origin,'definitions':{'base':definition,'marker':marker},
            'parts':[
                {'name':'root','position':[.22,.3,-.17],'rotation':[17,-23,41]},
                {'name':'plate','definition':'base','parent':'root','rotation':[11,9,-18]},
                {'name':'marker','definition':'marker','repeat':{'mode':'surface','points':points},
                 'attach':{'part':'plate','own_socket':'foot',
                           'surface':{'direction':[0,-2,0],'max_distance_m':1,
                                      'tangent':[0,0,1],'offset_m':-.005}}},
                {'name':'manual','definition':'marker','rotation':[0,32,0],
                 'attach':{'part':'plate','frame':{'position':[.15,.22,.11],'up':[0,1,1],'forward':[0,0,1]},
                           'own_frame':{'position':[0,-.04,0]},'align':'keep'}},
            ],
            'checks':[
                {'kind':'surface_gap','probe':['marker','foot'],'target':'plate','search_m':.09,
                 'range_m':[-.005001,-.004999],'intent':'insertion'},
                {'kind':'surface_distance','probe':['marker_1','foot'],'target':'plate',
                 'range_m':[.004999,.005001]},
            ]}})
    return {'schema':1,'assets':assets}


class SpatialAssembly(unittest.TestCase):
    def test_imported_surface_and_manual_mount_survive_origins(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            request=out/'request.json'
            json_write(request,_request())
            result=build(request,out/'build')
            self.assertEqual(audit(out/'build')['summary'],{'pass':4,'review':0,'error':0})
        for asset in result['assets'][1:]:
            meta=asset['metadata']['composition']
            for name in ('marker','marker_1'):
                self.assertEqual(meta['parts'][name]['parent'],'plate')
                frame=meta['placements'][name]
                self.assertAlmostEqual(frame['hit_local'][1],.21,places=7)
            parent=meta['parts']['plate']
            mat=Rotation.from_quat(parent['world_rotation_xyzw']).as_matrix()
            foot=meta['socket_frames']['manual']['foot']
            np.testing.assert_allclose(foot['position'],mat @ [.15,.22,.11]+parent['world_translation'])
            child=Rotation.from_quat(meta['parts']['manual']['world_rotation_xyzw']).as_matrix()
            np.testing.assert_allclose(mat.T@child,Rotation.from_euler('y',32,degrees=True).as_matrix(),atol=1e-8)
            self.assertAlmostEqual(meta['checks'][0]['value'],-.005,places=8)
        self.assertAlmostEqual(result['assets'][1]['metadata']['bounds']['min'][1],0,places=7)

    def test_grid_is_reproducible_without_repeating_subtrees(self):
        part={'name':'pin','definition':'pin',
              'attach':{'part':'base','surface':{'origin':[1,1,1],'direction':[0,-1,0],'max_distance_m':2}},
              'repeat':{'mode':'surface','counts':[3,2],'step_u':[.2,0,0],'step_v':[0,0,.4],
                        'jitter':.12,'seed':41}}
        get=lambda p: [x[0]['attach']['surface']['origin'] for x in expand_parts([p]).values()]
        self.assertEqual(get(part),get(deepcopy(part)))
        self.assertEqual(len(get(part)),6)
        next_seed=deepcopy(part)
        next_seed['repeat']['seed']=42
        self.assertNotEqual(get(part),get(next_seed))

    def test_rays_reject_misses_and_parallel_tangent(self):
        point=[[[-1.,0,-1],[-1.,0,1],[1.,0,1]],[[1.,0,1],[1.,0,-1],[-1.,0,-1]]]
        surface=_Surface(point)
        ray=partial(_project,surface)
        params={'origin':[0,1,0],'direction':[0,-1,0],'max_distance_m':2}
        m,hit,t=ray(params)
        np.testing.assert_allclose(hit,[0,0,0])
        np.testing.assert_allclose(m[:3,1],[0,1,0])
        self.assertAlmostEqual(t,1)
        for override in ({'origin':[3,1,0]}, {'max_distance_m':.5}, {'direction':[0,1,0]}):
            with self.assertRaisesRegex(AssetError,'ray missed'):
                ray({**params,**override})
        with self.assertRaisesRegex(AssetError,'parallel'):
            ray({**params,'tangent':[0,1,0]})
        np.testing.assert_allclose(ray({**params,'origin':[0,-1,0],'direction':[0,1,0],'side':'both'})[1],0)

    def test_real_surface_clearance_including_crossings(self):
        triangle=np.array([[[0.,0,0],[1,0,0],[0,1,0]]])
        self.assertAlmostEqual(_mesh_distance(triangle,triangle+[0,0,.04]),.04)
        self.assertAlmostEqual(_mesh_distance(triangle,triangle+[2,0,0]),1)
        crossing=np.array([[[.24,.24,-1],[.24,.24,1],[.24,2,1]]])
        self.assertEqual(_mesh_distance(triangle,crossing),0)
        coplanar=np.array([[[.6,-1,0],[.6,1,0],[-1,.6,0]]])
        self.assertEqual(_mesh_distance(triangle,coplanar),0)
        # Boxes need a real surface test: identical rotation yields overlapping
        # AABBs but their thin sides remain separated.
        box=primitive({'shape':'box','size':[1,.06,.10]}).mesh
        mesh=box.positions[box.triangles]
        rotation=Rotation.from_euler('z',40,degrees=True).as_matrix()
        a=mesh@rotation.T
        b=(mesh+[0,.08,0])@rotation.T
        self.assertTrue(np.all(np.maximum(a.min((0,1)),b.min((0,1)))<np.minimum(a.max((0,1)),b.max((0,1)))))
        self.assertAlmostEqual(_mesh_distance(a,b),.02)

    def test_open_loft_preserves_wall_uvs_and_socket(self):
        spec={'shape':'loft','outline':[[-.1,-.1],[.1,-.1],[.1,.1],[-.1,.1]],
              'sections':[{'y':0,'socket':'start'},{'y':.2,'socket':'end'}],'steps':2}
        closed=primitive(spec)
        open_=primitive({**spec,'caps':'none'})
        self.assertEqual(set(open_.slots),{'side'})
        self.assertEqual(closed.sockets,open_.sockets)
        for channel in ('positions','normals','uv','triangles'):
            a=getattr(open_.mesh,channel)
            np.testing.assert_array_equal(getattr(closed.mesh,channel)[:len(a)],a)
        self.assertEqual(set(primitive({**spec,'caps':'end'}).slots),{'side','top'})

    def test_probe_assertion_aborts_build(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            data=_request()
            data['assets'][1]['params']['checks'][0]['range_m']=[.01,.02]
            json_write(out/'request.json',data)
            with self.assertRaisesRegex(AssetError,r'surface_gap\) failed'):
                build(out/'request.json',out/'build')
            self.assertFalse((out/'build').exists())


if __name__=='__main__':
    unittest.main()
