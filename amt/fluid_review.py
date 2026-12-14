"""CPU diagnostic rendering of the actual exported liquid mesh and atlas tiles.
Not a production shader, no scene-color refraction or runtime physics.
"""
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw
from .common import json_read,require
from .glb import read
from .character_assets import accessor


def normalized(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)


def raster(path,mode,w=420,h=320):
    doc,blob=read(path);prim=doc['meshes'][0]['primitives'][0];p,n,uv=[accessor(doc,blob,prim['attributes'][k]).astype(float) for k in ('POSITION','NORMAL','TEXCOORD_0')];faces=accessor(doc,blob,prim['indices']).reshape(-1,3)
    view=normalized(np.array([.35,.86,.37] if mode in ('channel','pool') else [.25,.24,.94]));right=normalized(np.cross([0,1,0],view));up=np.cross(view,right)
    xy=p@np.stack([right,-up]).T;lo=xy.min(0);hi=xy.max(0);scale=min((w-48)/max(hi[0]-lo[0],.001),(h-50)/max(hi[1]-lo[1],.001));xy=(xy-(lo+hi)/2)*scale+[w/2,h/2];z=p@view
    depth=np.full((h,w),-np.inf);out_uv=np.zeros((h,w,2));out_n=np.zeros((h,w,3));out_t=np.zeros_like(out_n);out_b=np.zeros_like(out_n)
    for tri in faces:
        q=xy[tri];lx,ly=np.maximum(np.floor(q.min(0)).astype(int),0);hx,hy=np.minimum(np.ceil(q.max(0)).astype(int),[w-1,h-1]);
        if hx<lx or hy<ly:continue
        yy,xx=np.mgrid[ly:hy+1,lx:hx+1];v0=q[1]-q[0];v1=q[2]-q[0];den=v0[0]*v1[1]-v0[1]*v1[0]
        if abs(den)<1e-10:continue
        a=((xx+.5-q[0,0])*v1[1]-(yy+.5-q[0,1])*v1[0])/den;b=(v0[0]*(yy+.5-q[0,1])-v0[1]*(xx+.5-q[0,0]))/den;weights=np.stack([1-a-b,a,b],-1);zz=weights@z[tri];sl=np.s_[ly:hy+1,lx:hx+1];mask=(weights.min(-1)>=-1e-8)&(zz>depth[sl]);
        if not mask.any():continue
        depth[sl][mask]=zz[mask];out_uv[sl][mask]=(weights@uv[tri])[mask];nn=normalized(weights@n[tri]);out_n[sl][mask]=nn[mask]
        dp=p[tri[1:]]-p[tri[0]];duv=uv[tri[1:]]-uv[tri[0]]
        if abs(np.linalg.det(duv))>1e-10:tt,bb=np.linalg.solve(duv,dp)
        else:tt,bb=right,up
        out_t[sl][mask]=normalized(tt-nn*np.sum(nn*tt,axis=-1,keepdims=True))[mask];out_b[sl][mask]=normalized(bb-nn*np.sum(nn*bb,axis=-1,keepdims=True))[mask]
    return depth>-np.inf,out_uv,out_n,out_t,out_b,view,(right,up,lo,hi,scale)


def render_preview(base,meta,out):
    c=json_read(base/meta['fluid_authoring']['integration']);mode=c['mode'];mask,uv,normal,tangent,bitangent,view,projection=raster(base/c['mesh']['file'],mode);h,w=mask.shape;yy,xx=np.mgrid[:h,:w];back=np.zeros((h,w,3),float);back[:]=[.12,.15,.19];grid=((xx%36==0)|(yy%36==0));back[grid]=[.16,.19,.23];back+=.035*(1-yy/h)[...,None]
    maps={}
    for name,file in c['maps'].items():
        with Image.open(base/file) as im:maps[name]=np.asarray(im).copy()
    s=c['appearance'];images=[];droplet_data=json_read(base/c['splash']['file']) if c['splash'] else None;
    sprites=[]
    if droplet_data:
        with Image.open(base/c['splash']['atlas']) as im:
            for r in c['splash']['sprites']:
                x,y,w0,h0=r['xywh'];sprites.append(im.crop((x,y,x+w0,y+h0)).convert('RGBA'))
    local=np.clip(uv,0,1-1e-10) if mode=='pool' else uv%1.;light=normalized(np.array([-.45,.85,.4]));half=normalized(light+view);f0=((s['ior']-1)/(s['ior']+1))**2
    for i,r in enumerate(c['frames']):
        x,y,n,m=r['xywh'];ix=x+np.minimum(n-1,np.int32(local[...,0]*n));iy=y+np.minimum(m-1,np.int32(local[...,1]*m));rgba=maps['color'][iy,ix]/255.;matn=maps['normal'][iy,ix]/127.5-1;nn=normalized(matn[...,0,None]*tangent+matn[...,1,None]*bitangent+matn[...,2,None]*normal);nn=np.where((nn@view<0)[...,None],-nn,nn);nv=np.clip(nn@view,0,1);nl=np.clip(nn@light,0,1);nh=np.clip(nn@half,0,1);f=f0+(1-f0)*(1-nv)**5;rough=np.clip(s['roughness']+maps['masks'][iy,ix,0]/255*.55+maps['masks'][iy,ix,1]/255*.6,.035,1);spec=np.minimum(.95,nh**(2/(rough**2))*f0*2/(.12+rough**2));rgb=(rgba[...,:3]**2.2)*(.25+.75*nl[...,None]);rgb+=f[...,None]*np.array([.48,.65,.82])*.65+spec[...,None]
        if 'emission' in maps:rgb+=(maps['emission'][iy,ix]/255.)**2.2*s['emission_strength']
        rgb=np.clip(rgb,0,None);rgb=rgb/(1+.15*np.max(rgb,axis=-1,keepdims=True));a=rgba[...,3]*mask;a=np.maximum(a,f*.6*mask*(rgba[...,3]>0))
        if mode=='pool' and 'height' in maps:
            unit=c['height_encoding']['scale_m']/65535
            decoded=maps['height'][iy,ix]*unit
            a*=decoded>max(1e-5,unit)
        out_rgb=np.clip(rgb*a[...,None]+back**2.2*(1-a[...,None]),0,1)**(1/2.2);im=Image.fromarray(np.uint8(np.clip(out_rgb,0,1)*255+.5),'RGB');
        if droplet_data:
            # A bounded preview of emitter data only; no collision or mass coupling.
            from .fluid_motion import _droplet_positions
            dr=droplet_data;right,up,lo,hi,scale=projection
            age=c['sample_times_s'][i]-np.asarray(dr['spawn_phase_s'])
            if dr.get('schedule')=='transport':
                age%=dr['period_s']
            live=(age>=0)&(age<dr['lifetime_s'])
            pos=_droplet_positions(dr,np.maximum(age,0))
            coords=(pos@np.stack([right,-up]).T-(lo+hi)/2)*scale+[w/2,h/2]
            for j,(cx,cy) in enumerate(coords):
                if not live[j] or not (0<=cx<w and 0<=cy<h):continue
                radius=max(1,min(18,int(dr['radius_m']*dr['radius_scales'][j]*scale)));sprite=sprites[j%len(sprites)].resize((radius*2,radius*2),Image.Resampling.LANCZOS);im.paste(sprite,(round(cx)-radius,round(cy)-radius),sprite)
        d=ImageDraw.Draw(im);d.text((10,8),f'{mode.upper()}  |  {c["sample_times_s"][i]:.2f} s',fill='white');d.text((10,h-15),'CPU surface preview - no refraction or collision',fill='#bbc6d0');images.append(im)
    duration=max(10,round(100/c['fps'])*10);opts={'loop':0} if c['loop'] else {};images[0].save(out,save_all=True,append_images=images[1:],duration=duration,disposal=2,**opts);return {'frames':len(images),'note':'Actual proxy mesh and synchronized map samples; approximate diagnostic lighting, not engine shader. Optional droplets are diagnostic ballistic samples without collisions.'}
