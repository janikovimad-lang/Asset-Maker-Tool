"""Regression cases for the new material path. Also runnable with unittest."""
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image

from amt.detail_surfaces import detail
from amt.project import build
from amt.surface_fields import evaluate_fields
from amt.universal_material import compose, verify_material_contract


class ArtisticMaterials(unittest.TestCase):

    def test_foundation_matches_default_and_blends_only_authored_channels(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            for name in ('old','base','coated'):
                (out/name).mkdir()
            options={'style':'painted_metal','wear':.2,'relief_mm':.9}
            common={'size':128,'tile_m':.32,'seed':8}
            detail(SimpleNamespace(output=out/'old'),{**common,**options})
            base={**common,'base':{'detail':options}}
            compose(SimpleNamespace(output=out/'base'),base)
            for role in ('basecolor','height','normal','orm'):
                filename=role+'.png'
                self.assertEqual((out/'old'/filename).read_bytes(),(out/'base'/filename).read_bytes())
            coat=compose(SimpleNamespace(output=out/'coated'),
                         {**base,'layers':[{'mask':.5,'surface':{'roughness':.95}}]})
            for role in ('basecolor','height','normal'):
                filename=role+'.png'
                self.assertEqual((out/'old'/filename).read_bytes(),(out/'coated'/filename).read_bytes())
            self.assertNotEqual((out/'old'/'orm.png').read_bytes(),(out/'coated'/'orm.png').read_bytes())
            self.assertEqual(coat['surface_authoring']['layers'][0]['changed_channels'],['roughness'])

    def test_fields_alignment_repeatability_and_resolution(self):
        common={'kind':'blocks','scale_m':[.25,.25],'seed':17,'variation':.65,'joint_m':.02}
        spec={'face':common,'shade':{**common,'output':'variation'},
              'cloth':{'kind':'weave','scale_m':.125},
              'pores':{'kind':'marks','length_m':.028,'width_m':.023,'count':128}}
        a, desc=evaluate_fields(None,spec,256,1,7)
        b,_=evaluate_fields(None,spec,256,1,7)
        for k in spec:
            self.assertTrue(np.array_equal(a[k],b[k]))
            self.assertGreater(a[k].max()-a[k].min(),.5)
        self.assertAlmostEqual(a['face'][0].mean(),a['face'][-1].mean())
        self.assertAlmostEqual(a['cloth'][0].mean(),a['cloth'][-1].mean(),places=5)
        self.assertEqual(desc['shade']['effective_scale_m'],[.25,.25])
        # Every horizontal variation discontinuity in a face row lies in a joint.
        steps=np.flatnonzero(np.diff(a['shade'][32]))
        self.assertTrue(len(steps)>=3 and np.all(a['face'][32,steps]<.05))
        with self.assertRaisesRegex(ValueError,'even'):
            evaluate_fields(None,{'w':{'kind':'weave','scale_m':.2}},256,1)
        with self.assertRaisesRegex(ValueError,'under-resolved'):
            evaluate_fields(None,{'p':{'kind':'marks','length_m':.02,'width_m':.001}},256,1)

    def test_coverage_emission_bundle_optimization_and_glb(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            raw={'id':'source','kind':'material.compose','params':{
                'size':64,'tile_m':.2,'alpha_mode':'MASK','alpha_cutoff':.4,
                'base':{'surface':{'color':[.3,.4,.5],'emission':[.1,.8,.2]}},
                'fields':{'divisions':{'kind':'bands','cycles':[2,0]}},
                'layers':[{'mask':'divisions','surface':{'opacity':0}}]}}
            assets=[raw,{'id':'small','kind':'material.optimize','depends':['source'],
                         'params':{'material':'source','max_size':32}},
                    {'id':'mesh','kind':'model.compose','depends':['small'],'params':{
                        'definitions':{'prop':{'geometry':{'shape':'box','size':[.2,.01,.2]},'material':'small'}},
                        'parts':[{'name':'plate','definition':'prop'}]}}]
            manifest=root/'request.json'
            manifest.write_text(json.dumps({'schema':1,'assets':assets}))
            build(manifest,root/'run')
            built=root/'run/assets'
            for id in ('source','small'):
                base=built/id
                m=json.loads((base/'asset.json').read_text())
                info=verify_material_contract(base,m)
                self.assertEqual(info['maps']['emission']['mode'],'RGB')
                self.assertEqual(info['maps']['basecolor']['mode'],'RGBA')
                with Image.open(base/'basecolor.png') as im:
                    self.assertLess(im.getchannel('A').getextrema()[0],64)
            glb=(built/'mesh/model.glb').read_bytes()
            n=struct.unpack_from('<I',glb,12)[0]
            m=json.loads(glb[20:20+n])['materials'][0]
            self.assertEqual(m['alphaMode'],'MASK')
            self.assertEqual(m['alphaCutoff'],.4)
            self.assertIn('emissiveTexture',m)

    def test_opacity_contract_rejects_accidental_drop(self):
        options={'tile_m':.2,'size':64,'base':{'surface':{'color':[.3,.4,.5]}}}
        with TemporaryDirectory() as td:
            ctx=SimpleNamespace(output=Path(td))
            with self.assertRaisesRegex(ValueError,'opacity'):
                compose(ctx,{**options,'alpha_mode':'BLEND'})
            options['base']['surface']['opacity']=.47
            with self.assertRaisesRegex(ValueError,'opacity'):
                compose(ctx,options)
            options['base']['surface']['emission']=[.3,1,.2]
            with self.assertRaisesRegex(ValueError,'emission'):
                compose(ctx,{**options,'alpha_mode':'BLEND','outputs':['basecolor','orm']})
            m=compose(ctx,{**options,'alpha_mode':'BLEND'})
            self.assertEqual(m['alpha_mode'],'BLEND')
            with Image.open(ctx.output/'basecolor.png') as im:
                self.assertEqual(im.getchannel('A').getextrema(),(120,120))


if __name__=='__main__':
    unittest.main()
