"""Regression tests for selected fusion, repetition and hybrid pose contracts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from amt.animation_review import deformed, poses
from amt.common import AssetError, json_write
from amt.glb import read
from amt.motion_quality import review_motion
from amt.project import build
from amt.quality import audit
from amt.registry import available
from amt.rigging import segment_weights


ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'examples/advanced_organic.json'


class AdvancedOrganic(unittest.TestCase):
    def test_allowed_influences_keep_joint_indices(self):
        points=np.array([[0,.32,0],[0,.91,0]])
        joints=np.array([[0,0,0],[0,.3,0],[0,.9,0]])
        i,w=segment_weights(points,joints,[-1,0,1],.25,allowed=[1,2])
        self.assertEqual(set(i[w>0]),{1,2})
        np.testing.assert_allclose(w.sum(axis=1),1)
        self.assertTrue(np.all(i[:,2:]==0))

    def test_identical_repeats_share_mesh_and_keep_variant_offsets(self):
        source=FIXTURE
        with TemporaryDirectory() as td:
            out=Path(td)
            data=json.loads(source.read_text())
            asset=next(a for a in data['assets'] if a['id']=='canopy_instanced')
            # Keep one branch and three leaf instances for a focused regression.
            parts=asset['params']['parts']
            asset['params']['parts']=[parts[0],parts[1],parts[6]]
            parts[6]['repeat']['count']=3
            json_write(out/'req.json',{'schema':1,'assets':[asset]})
            build(out/'req.json',out/'build')
            self.assertEqual(audit(out/'build')['summary']['pass'],1)
            doc,_=read(out/'build/assets/canopy_instanced/model.glb')
            blades=[n for n in doc['nodes'] if n['name'].startswith('blade')]
            self.assertEqual(len({tuple(n['translation']) for n in blades}),3)
            # Material choice may create a separate mesh, while a repeated
            # material variant must still share mesh indices.
            self.assertLessEqual(len({n['mesh'] for n in blades}),3)
            parts[6].pop('materials')
            json_write(out/'req.json',{'schema':1,'assets':[asset]})
            build(out/'req.json',out/'same')
            doc,_=read(out/'same/assets/canopy_instanced/model.glb')
            self.assertEqual(len({n['mesh'] for n in doc['nodes'] if n['name'].startswith('blade')}),1)

    def test_budget_fails_before_large_expansion(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            data=json.loads(FIXTURE.read_text())
            asset=data['assets'][0]
            asset['params']['budget']['max_parts']=10
            json_write(out/'request.json',{'schema':1,'assets':[asset]})
            with self.assertRaisesRegex(AssetError,'expanded part budget'):
                build(out/'request.json',out/'build')
            self.assertFalse((out/'build').exists())

    @unittest.skipUnless(available('blender_executable'),'Optional Blender backend')
    def test_fusion_and_hybrid_skin_are_remeasured_from_glb(self):
        with TemporaryDirectory() as td:
            out=Path(td)/'build'
            manifest=build(FIXTURE,out,selected_ids=['flex_motion'])
            fused=next(a['metadata'] for a in manifest['assets'] if a['id']=='flex_fused')
            group=fused['organic_authoring']['fusion']['elastic_body']
            self.assertEqual(group['levels'][0]['connected_components'],1)
            self.assertTrue(group['levels'][0]['closed_edge_manifold'])
            q=out/'assets/flex_motion/model.glb'
            r=review_motion(q,'controlled_flex',[
                {'kind':'vertex_contact','node':'base_shell','target':[0,0,0],'maximum':1e-6},
                {'kind':'plane_penetration','node':'elastic_body','plane':{'normal':[0,1,0],'offset_m':0},'maximum':.002}
            ],samples=10,nodes=['tool_socket'])
            self.assertTrue(r['passed'])
            d,b=read(q)
            rest,move=poses(d,b,'controlled_flex',[0,1])
            base=lambda pose:{d['nodes'][i]['name']:x for i,_,x in deformed(d,b,pose)}
            a,c=base(rest),base(move)
            np.testing.assert_allclose(a['base_shell'],c['base_shell'],atol=2e-6)
            self.assertGreater(float(np.abs(a['elastic_body']-c['elastic_body']).max()),.2)
            self.assertEqual(audit(out)['summary']['error'],0)


if __name__=='__main__':
    unittest.main()
