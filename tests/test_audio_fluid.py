"""Regression cases for authored contacts and independent fluid decoding."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from amt.audio_composition import synthesize
from amt.audio_review import _compare
from amt.common import AssetError
from amt.fluid_motion import droplets, properties
from amt.project import build
from amt.quality import audit
from examples.fluid_decode import inspect,scalar_png


ROOT=Path(__file__).resolve().parents[1]


class ContactFluid(unittest.TestCase):
    def test_force_duration_attenuates_high_partial(self):
        def synth(ms):
            spec={'type':'contact','design':{'contact_ms':ms,'bodies':[{'modes':[[3600,1,.08]]}]}}
            return synthesize(spec,4800,np.random.default_rng(16),1)
        self.assertGreater(np.linalg.norm(synth(.2)),20*np.linalg.norm(synth(18)))

    def test_splash_phase_and_trajectory(self):
        phys=properties({})
        d=droplets({'count':8,'schedule':'transport','phase':.25,'lifetime_s':.35,'drag':0.,
                    'trajectory_samples':5},phys,4,[.7,.1,0],period=1.)
        self.assertAlmostEqual(d['rate_per_s'],8)
        self.assertGreaterEqual(min(d['spawn_phase_s']),0)
        self.assertLess(max(d['spawn_phase_s']),1.)
        xyz=np.asarray(d['trajectories']['positions_xyz_m'])
        np.testing.assert_allclose(xyz[:,0],np.tile([.7,.1,0],(8,1)))
        t=.35
        expected=np.array([.7,.1,0])+np.asarray(d['initial_velocities_xyz_m_s'])*t+[0,-.5*9.81*t*t,0]
        np.testing.assert_allclose(xyz[:,-1],expected)
        with self.assertRaisesRegex(AssetError,'Transport splash'):
            droplets({'schedule':'transport'},phys,4,[0,0,0])

    def test_actual_exports_and_explicit_fallback(self):
        with TemporaryDirectory() as work:
            folder=Path(work)
            out=folder/'out'
            build(ROOT/'examples/audio_fluid.json',out,selected_ids=['metal_contact','soft_contact','basin_cache'])
            self.assertEqual(audit(out)['summary'],{'pass':3,'review':0,'error':0})
            root=out/'assets'
            compare=_compare(root/'metal_contact/take_01.wav',root/'soft_contact/take_01.wav')
            self.assertLess(compare['spectral_cosine'],.40)
            self.assertGreater(compare['time_envelope_cosine'],.60)
            for x in compare['files']:
                self.assertAlmostEqual(x['loudness']['integrated_lufs'],-27,places=3)
            basin=root/'basin_cache'
            result=inspect(basin,-1)
            contract=json.loads((basin/'integration.json').read_text())
            self.assertFalse(result['maps']['height']['fallback'])
            self.assertLess(abs(result['decoded_volume_m3']-contract['motion']['ledger'][-1]['volume_m3']),2e-6)
            self.assertGreater(result['depth_wet_area_m2'],0)
            src,_=scalar_png(basin/'height.png')
            fallback=folder/'depth8.png'
            Image.fromarray(np.round(src/257).astype('uint8')).save(fallback)
            with self.assertRaisesRegex(ValueError,'16-bit precision'):
                scalar_png(fallback)
            low=inspect(basin,-1,fallback=fallback)
            self.assertTrue(low['maps']['height']['fallback'])
            self.assertEqual(low['maps']['height']['bits'],8)
            self.assertAlmostEqual(low['maps']['height']['max_step_m']/result['maps']['height']['max_step_m'],257.)


if __name__=='__main__':
    unittest.main()
