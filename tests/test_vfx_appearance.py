"""Playback, decoded passes and derived atlas regressions."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from amt.common import AssetError, json_write
from amt.effect_layers import PlanarLayer
from amt.project import build
from amt.quality import audit
from amt.vfx_atlas_contract import _audit_atlas, _delta_report
from amt.vfx_preview import _frames, preview


def _request(playback='periodic'):
    layer={'type':'planar','shape':'filament','scale':[.8,.72],
           'center':[-.02,0],'end_center':[.04,.02],'warp':.035,'flow':[.3,-.24],
           'color':[.17,.54,1],'hot_color':[.77,.91,1],'emission':1.4,'opacity':.48,
           'filament':{'paths':[[[-.68,.47],[-.23,.04],[.18,-.21],[.70,-.34]]],
                       'width':.045,'cycles':1,'flutter':.06}}
    request={'schema':1,'assets':[{'id':'field','kind':'vfx.compose','params':{
        'layers':[layer],'playback':playback,'size':64,'columns':5,'frames':20,'fps':20,
        'emission':True,'separate':True}}]}
    return request


class VFXAppearance(unittest.TestCase):
    def test_closed_motion_and_envelope_used_once(self):
        spec=_request()['assets'][0]['params']['layers'][0]
        layer=PlanarLayer(spec,64,5)
        for t in (0,.137,.5,.92):
            for a,b in zip(layer.render(t,periodic=True),layer.render(t+1,periodic=True)):
                np.testing.assert_allclose(a,b,atol=2e-6)
        half=PlanarLayer({**spec,'envelope':[[0,.5],[1,.5]]},64,5)
        for a,b in zip(layer.render(.23,periodic=True),half.render(.23,periodic=True)):
            np.testing.assert_allclose(a*.5,b,atol=2e-6)

    def test_periodic_loop_and_derived_tracks(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            request=_request()
            for id,cap in (('repack',64),('small',32)):
                request['assets'].append({'id':id,'kind':'vfx.optimize','depends':['field'],
                  'params':{'asset':'field','max_tile_size':cap,'columns':4,'padding':2}})
            json_write(out/'request.json',request)
            m=build(out/'request.json',out/'run')['assets']
            self.assertEqual(audit(out/'run')['summary'],{'pass':3,'review':0,'error':0})
            a,b,c=[x['metadata'] for x in m]
            ac,bc,cc=[x['atlas_contract'] for x in (a,b,c)]
            self.assertEqual(ac['timeline'],bc['timeline'])
            self.assertEqual(ac['timeline'],cc['timeline'])
            self.assertEqual(ac['tile_sha256'],bc['tile_sha256'])
            self.assertEqual(cc['tile_size'],[32,32])
            self.assertNotEqual(ac['tile_sha256'],cc['tile_sha256'])
            root=out/'run/assets/field'
            measurement,_=_audit_atlas(root,a)
            self.assertLess(measurement['decoded_temporal']['beauty']['seam_over_median'],2)
            self.assertFalse(measurement['decoded_temporal']['emission']['review'])
            frames=_frames(root,a,channel='split')
            self.assertEqual(len(frames),20)
            changed=deepcopy(a)
            changed['atlas_contract']['tile_sha256']['emission'][4]='0'*64
            with self.assertRaisesRegex(AssetError,'checksum'):
                _audit_atlas(root,changed)
            preview(root,out/'periodic.gif',channel='emission')
            with Image.open(out/'periodic.gif') as im:
                self.assertEqual(im.info['loop'],0)

    def test_incompatible_periodic_modes_rejected(self):
        for edit in ({'envelope':[[0,0],[1,1]]},{'spin':40},None):
            with self.subTest(edit=edit),TemporaryDirectory() as td:
                p=Path(td)
                r=_request()
                layers=r['assets'][0]['params']['layers']
                if edit is None:
                    layers.append({'type':'volume','grid':24})
                else:
                    layers[0].update(edit)
                json_write(p/'request.json',r)
                with self.assertRaisesRegex(AssetError,'Periodic|Transported volume'):
                    build(p/'request.json',p/'output')

    def test_hold_preserves_visible_end_without_wrap(self):
        with TemporaryDirectory() as td:
            p=Path(td)
            for mode in ('one_shot','finite_hold'):
                r=_request(mode)
                f=p/(mode+'.json')
                json_write(f,r)
                m=build(f,p/mode)['assets'][0]['metadata']
                base=p/mode/'assets/field'
                result,notes=_audit_atlas(base,m)
                self.assertFalse(notes)
                self.assertNotIn('seam',result['decoded_temporal']['beauty'])
                self.assertFalse(m['loop'])
                self.assertEqual(result['timeline']['after_last'],'hold' if mode=='finite_hold' else 'hide')
                dest=p/(mode+'.gif')
                preview(base,dest,channel='alpha')
                with Image.open(dest) as im:
                    self.assertNotIn('loop',im.info)
                    im.seek(im.n_frames-1)
                    self.assertGreaterEqual(im.info['duration'],800 if mode=='finite_hold' else 350)

    def test_visible_interior_delta_does_not_hide_a_seam(self):
        tiles=[Image.new('RGB',(16,16),(k*12,32,12)) for k in range(8)]
        r=_delta_report(tiles,True)
        self.assertTrue(r['review'])
        self.assertGreater(r['seam'],r['adjacent_max'])


if __name__=='__main__':
    unittest.main()
