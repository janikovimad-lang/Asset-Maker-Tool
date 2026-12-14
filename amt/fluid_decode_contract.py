"""Portable, versioned descriptions for the maps actually written by fluid.compose."""
from .common import require


PNG_HEADER = b'\x89PNG\r\n\x1a\n'


def _map_contract(c):
    height=c['height_encoding']
    ripple=c['ripple_encoding']
    speed=c['flow_encoding']['scale_m_s']
    roles={
        'color':{'channels':['R','G','B','A'],'rgb_transfer':'sRGB','alpha':'straight linear coverage'},
        'normal':{'channels':['tangent_U','tangent_V','normal'],'components':'2 * unorm - 1','transfer':'linear',
                  'basis':'U right, V down; invert V component if required by consumer'},
        'masks':{'channels':['foam','crust','emission_weight'],'transfer':'linear'},
        'flow':{'channels':['velocity_U','velocity_V','magnitude'],'transfer':'linear',
                'axes':c['flow_encoding']['axes'],'velocity_scale_m_s':speed,
                'components':'(2 * unorm - 1) * velocity_scale_m_s',
                'magnitude_unorm_divisor_m_s':2**.5*speed},
        'emission':{'channels':['R','G','B'],'rgb_transfer':'sRGB',
                    'linear_gain':c['appearance']['emission_strength']},
        'height':{'channels':['depth'],'transfer':'linear','unit':'m',
                  'scale':height['scale_m'] if height else None,'offset':0.},
        'ripple':{'channels':['displacement'],'transfer':'linear','unit':'m',
                  'scale':2*ripple['amplitude_m'] if ripple else None,
                  'offset':-ripple['amplitude_m'] if ripple else None},
    }
    for k,file in c['maps'].items():
        roles[k]['file']=file
        roles[k]['bits_per_channel']=16 if k in ('height','ripple') else 8
    return {'version':1,'roles':{k:roles[k] for k in c['maps']},'atlas_size_px':c['size'],
            'tile_origin':'top_left','tile_uv':{'pool':'clamp','path':'repeat before atlas lookup'},
            'sample_address':'texel centers; keep bilinear taps inside tile or its gutter',
            'precision_fallback':'uint8 scalar only by explicit opt-in; same scale/offset; report increased quantization'}


def _timeline_contract(c):
    return {'mode':'periodic' if c['loop'] else 'finite_hold',
            'interval_s':1/c['fps'],'sample_count':len(c['frames']),
            'sample_times_s':c['sample_times_s'],
            'period_s':c['sample_span_s'] if c['loop'] else None,
            'hold_from_s':None if c['loop'] else c['sample_times_s'][-1]}


def _validate_png(path,role):
    # IHDR records the on-disk channel depth even when an image decoder exposes a wider array.
    with path.open('rb') as f:
        header=f.read(29)
    require(len(header)==29 and header[:8]==PNG_HEADER and header[12:16]==b'IHDR',
            'Expected PNG header for fluid map')
    channels=len(role['channels'])
    color_type={1:0,3:2,4:6}[channels]
    require(header[24]==role['bits_per_channel'] and header[25]==color_type,
            'Fluid PNG cannot be decoded at declared precision or channel layout')
