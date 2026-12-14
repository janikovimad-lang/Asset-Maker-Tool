"""One example of composing low-level AMT operations; no prescribed asset pipeline.
Run from AMT root: python -m examples.composable output/composable
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from amt.data_core import Field, surface_mask, displace_vertices, export_field
from amt.audio_graph import render_graph, export_stems
from amt.audio_dsp import metrics
from amt.fluid_motion import properties, simulate_pool
from amt.bridge_data import pack_scalar16
from amt.common import json_write


def run(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    # One spatial mask drives geometry and material; no fixed meaning of the field.
    y,x=np.mgrid[0:64,0:64]/63
    damage=Field(np.exp(-((x-.5)**2+(y-.5)**2)/.025),(0.,0.),(1/63,1/63),('z','x'),'1')
    grid=damage.positions();mask=surface_mask(damage,grid)
    # A thin surface represented by 3D points in the declared Z,Y,X ordering.
    values=np.stack([grid[...,0],np.zeros_like(x),grid[...,1]],-1)
    sample3d=Field(np.repeat(damage.values[:,None,:],2,axis=1),(0.,0.,0.),(1/63,1.,1/63),('z','y','x'))
    changed=displace_vertices(values,np.broadcast_to([0,-1,0],values.shape),sample3d,scale=.12)
    export_field(root/'shared_mask',damage);export_field(root/'displaced_vertices',damage.with_values(changed,unit='m'))
    Image.fromarray(np.uint8(mask*255+.5)).save(root/'material_mask.png')
    # Reuse an authored spatial pattern as the elevation bed for a thin-liquid cache.
    p={'extent_m':[1,1],'source_uv':[.2,.5],'source_radius_m':.08,'inflow_m3_s':.003,'capacity_m3':.006,'max_depth_m':.04,'bed_m':(-.08*damage.values).tolist(),'obstacles_uv':[[[.7,0],[.75,0],[.75,1],[.7,1]]],'spill_policy':'redistribute'}
    cfg,h,flows,ledger,info=simulate_pool(p,properties({'viscosity_pa_s':.02}),64,12,2.)
    export_field(root/'liquid_depth',damage.with_values(h[-1],unit='m'))
    export_field(root/'liquid_velocity',damage.with_values(flows[-1][...,::-1],unit='m/s')) # pool XY -> field Z,X
    Image.fromarray(np.uint16(np.clip(h[-1]/cfg['max_depth_m'],0,1)*65535+.5)).save(root/'depth16.png')
    pack_scalar16(root/'depth16.png',root/'depth_rg.png')
    # A reusable audio application: existing contact and harmonic sources plus a custom graph.
    nodes={
        'resonance':{'op':'synth','params':{'type':'modal','design':{'material':'steel','decay_scale':2}}},
        'motion':{'op':'oscillator','params':{'hz':4}},
        'hum':{'op':'oscillator','inputs':['motion'],'params':{'hz':84,'fm_hz':22}},
        'hum_env':{'op':'envelope','inputs':['hum'],'params':{'keys':[[0,0],[.12,.6],[.6,.4],[1,0]]}},
        'echo':{'op':'delay','inputs':['resonance'],'params':{'seconds':.09,'feedback':.4,'wet':.3}},
        'mix':{'op':'mix','inputs':['echo','hum_env'],'params':{'gains_db':[-2,-8]}}
    }
    audio=render_graph(nodes,['echo','hum_env','mix'],duration=1.5,seed=12)
    stems=export_stems(root/'audio',{'metal':audio['echo']*10**(-2/20),'hum':audio['hum_env']*10**(-8/20)},fade_ms=8)
    json_write(root/'report.json',{'liquid_ledger':ledger,'liquid_solver':info,'audio_metrics':metrics(audio['mix']),'stems':stems,'limitations':'Offline sample application, not an engine or listening/render approval.'})

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out');run(ap.parse_args().out)
