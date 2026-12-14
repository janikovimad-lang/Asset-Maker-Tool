from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from PIL import Image
from amt.project import build, ProjectDocument
from amt.authoring import AssetBundle
from amt.glb import read
from amt.character_assets import accessor
from examples.check_imported_atlas import compare


class FinalRelease(unittest.TestCase):
    def test_surface_points_on_actual_glb_after_profile_edit(self):
        for radius in (.05,.12):
            with TemporaryDirectory() as temp:
                root=Path(temp)
                part=dict(name='stem',kind='sweep',path=[[0,0,0],[0,1,0]],
                          profile=[[0,radius,radius],[1,radius,radius]],steps=8,sides=8)
                uv=[.11,.22]
                params=dict(parts=[part],origin='center',anchors={'mount':dict(part='stem',uv=uv)})
                project=ProjectDocument(root,dict(schema=1,assets=[dict(id='obj',kind='model.organic',params=params)]))
                build(project,root/'out')
                bundle=AssetBundle(root/'out')
                mount=bundle.contract('obj',role='model')['roles']['model']['surface_anchors']['points']['mount']
                doc,blob=read(bundle.file('obj'))
                prim=doc['meshes'][0]['primitives'][0]
                idx=accessor(doc,blob,prim['indices']).reshape(-1,3)[mount['triangle']]
                pos=accessor(doc,blob,prim['attributes']['POSITION'])[idx]
                tex=accessor(doc,blob,prim['attributes']['TEXCOORD_0'])[idx]
                weights=np.linalg.solve(np.vstack((tex.T,np.ones(3))),[*uv,1])
                self.assertTrue(np.all(weights >= 0))
                expected=weights@pos+doc['nodes'][0]['translation']
                np.testing.assert_allclose(mount['position_m'],expected,atol=1e-6)
                self.assertAlmostEqual(np.dot(mount['normal'],mount['tangent_u']),0)

    def test_material_channels_and_atlas(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            p=dict(color=[.4,.4,.4],pattern='brushed',size=32)
            assets=[dict(id='base',kind='material.procedural',params=p),
                    dict(id='flat',kind='material.procedural',params=dict(p,normal_strength=0)),
                    dict(id='even',kind='material.procedural',params=dict(p,roughness_variation=0)),
                    dict(id='fx',kind='vfx.flipbook',params=dict(size=32,frames=4))]
            build(ProjectDocument(root,dict(schema=1,assets=assets)),root/'out')
            bundle=AssetBundle(root/'out')
            for variant,changed in [('flat','normal.png'),('even','orm.png')]:
                for f in ('basecolor.png','normal.png','orm.png'):
                    self.assertEqual(bundle.file(variant,f).read_bytes()==bundle.file('base',f).read_bytes(),f!=changed)
            with Image.open(bundle.file('fx')) as im:
                data=bytearray(im.tobytes()); size=im.size
            path=root/'readback';path.write_bytes(data)
            self.assertTrue(compare(root/'out','fx','beauty',0,path,*size)['rgba_equal'])
            data[0]^=1;path.write_bytes(data)
            self.assertFalse(compare(root/'out','fx','beauty',0,path,*size)['rgba_equal'])
