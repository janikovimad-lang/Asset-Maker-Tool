"""Small independent consumer for a fluid integration manifest, no AMT imports."""
import argparse
import json
from pathlib import Path
import struct
import zlib

import numpy as np
from PIL import Image


def scalar_png(path, allow_8bit=False):
    data=Path(path).read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n':
        raise ValueError('Expected PNG')
    width,height,bits,color,compression,filter_method,interlace=struct.unpack_from('>IIBBBBB',data,16)
    if not (1<=width<=8192 and 1<=height<=8192):
        raise ValueError('Scalar PNG dimensions out of range')
    if color!=0 or bits not in (8,16) or interlace or compression or filter_method:
        raise ValueError('Expected non-interlaced scalar PNG')
    if bits!=16 and not allow_8bit:
        raise ValueError('Native 16-bit precision required; use explicit 8-bit fallback')
    cursor=8
    chunks=[]
    while cursor+12<=len(data):
        size,kind=struct.unpack_from('>I4s',data,cursor)
        if kind==b'IDAT':
            chunks.append(data[cursor+8:cursor+8+size])
        cursor+=size+12
    bpp=bits//8
    stride=width*bpp
    expected=(stride+1)*height
    decoder=zlib.decompressobj()
    raw=decoder.decompress(b''.join(chunks),expected+1)
    if len(raw)!=expected or not decoder.eof:
        raise ValueError('Unexpected scalar scanline size')
    lines=np.frombuffer(raw,dtype='uint8').reshape(height,stride+1)
    result=np.zeros((height,stride),dtype='uint8')
    above=bytearray(stride)
    for y,line in enumerate(lines):
        method=int(line[0])
        row=bytearray(line[1:])
        if method==2:
            row=bytearray((q+prev)&255 for q,prev in zip(row,above))
        elif method in (1,3,4):
            for x in range(stride):
                left=row[x-bpp] if x>=bpp else 0
                up=above[x]
                upper_left=above[x-bpp] if x>=bpp else 0
                predictor=left
                if method==3:
                    predictor=(left+up)//2
                elif method==4:
                    estimate=left+up-upper_left
                    predictor=min((left,up,upper_left),key=lambda pred:abs(estimate-pred))
                row[x]=(row[x]+predictor)&255
        elif method!=0:
            raise ValueError('Unknown PNG filter')
        result[y]=np.frombuffer(row,dtype='uint8')
        above=row
    return (result.view('>u2') if bits==16 else result),bits


def inspect(directory,index,*,fallback=None):
    info=json.loads((directory/'integration.json').read_text(encoding='utf-8'))
    rect=info['frames'][index]
    x,y,w,h=rect['xywh']
    area=np.s_[y:y+h,x:x+w]
    width,height=info['size']
    expected=np.array([x/width,y/height,(x+w)/width,(y+h)/height])
    if not np.allclose(expected,rect['uv_top_left'],rtol=0,atol=1e-8):
        raise ValueError('Atlas rectangle and UV do not match')
    report={'mode':info['mode'],'timeline':info['timeline']['mode'],'sample_time_s':info['sample_times_s'][index],'maps':{}}
    for key,role in info['decode']['roles'].items():
        if role['bits_per_channel']==16:
            override=fallback if key=='height' else None
            raw,bits=scalar_png(override or directory/role['file'],allow_8bit=override is not None)
            if raw.shape!=(height,width):
                raise ValueError('Scalar atlas dimensions changed')
            values=raw[area].astype(float)/((1<<bits)-1)*role['scale']+role['offset']
            report['maps'][key]={'bits':bits,'fallback':bits!=16,'max_step_m':role['scale']/((1<<bits)-1),
                                 'range_m':[float(values.min()),float(values.max())]}
            if key=='height':
                cell=info['motion']['solver']['cell_area_m2']
                wet=values>max(1e-5,role['scale']/((1<<bits)-1))
                report['decoded_volume_m3']=float(values.sum()*cell)
                report['depth_wet_area_m2']=float(wet.sum()*cell)
        else:
            with Image.open(directory/role['file']) as image:
                expected='RGBA' if key=='color' else 'RGB'
                if image.mode!=expected or image.size!=(width,height):
                    raise ValueError('Unexpected color map format')
                values=np.asarray(image)[area].astype(float)/255
            if key=='flow':
                velocity=(2*values[...,:2]-1)*role['velocity_scale_m_s']
                report['flow_speed_peak_m_s']=float(np.linalg.norm(velocity,axis=-1).max())
            elif key=='color':
                report['visible_pixels']=int(np.count_nonzero(values[...,3]))
            elif key=='emission':
                srgb=values[...,:3]
                linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
                report['peak_linear_emission']=float(linear.max()*role['linear_gain'])
            elif key=='normal':
                report['normal_length_error']=float(abs(np.linalg.norm(values*2-1,axis=-1)-1).max())
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--frame',type=int,default=-1)
    parser.add_argument('--fallback-height',type=Path)
    args=parser.parse_args()
    print(json.dumps(inspect(args.directory,args.frame,fallback=args.fallback_height),indent=2))
