"""Tileable multi-scale surface authoring. Artistic PBR estimates, not measured scans."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .common import Recipe, fields, integer, number, vec, require
from .materials import maps

PROFILES = {
    'concrete': ([.49,.47,.43], .82, 0), 'painted_steel': ([.14,.28,.32], .47, 0),
    'oak': ([.48,.29,.13], .65, 0), 'brushed_steel': ([.61,.64,.67], .34, 1),
    'brick': ([.53,.22,.13], .78, 0), 'rubber': ([.065,.07,.07], .87, 0),
}

def noise(rng,n,sigma):
    a=gaussian_filter(rng.standard_normal((n,n)),sigma,mode='wrap')
    return a/max(a.std(),1e-8)

def gray(a):
    return Image.fromarray(np.uint8(np.clip(a,0,1)*255+.5))

def surface(ctx,p):
    fields(p,('style','size','seed','color','wear','tile_m','relief_mm'),('style',))
    style=p['style']; require(style in PROFILES,'Unknown surface style')
    n=integer(p.get('size',512),'size',64,2048); seed=integer(p.get('seed',0),'seed',0,2**32-1)
    color,r,m=PROFILES[style]; color=np.array(vec(p.get('color',color),3,'color',0,1))
    wear=number(p.get('wear',.3),'wear',0,1); tile=number(p.get('tile_m',1),'tile_m',.05,20)
    relief=number(p.get('relief_mm',2),'relief_mm',0,30)/1000
    rng=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]/n
    broad=noise(rng,n,n/24); mid=noise(rng,n,n/110); fine=noise(rng,n,.65)
    h=.5+.09*mid+.025*fine; tint=.06*broad+.025*mid; rough=r+.04*mid; metal=np.full((n,n),m); ao=np.ones((n,n))
    rgb=color[None,None,:]*(1+tint[:,:,None]); rgb=np.broadcast_to(rgb,(n,n,3)).copy()
    if style=='concrete':
        pits=np.clip((mid+fine*.55-1.1)*.7,0,1)
        h-=.23*pits; rgb*=1-(.24*pits)[:,:,None]; ao-=.20*pits
    elif style=='painted_steel':
        scratch=noise(rng,n,(.55,n/24)); chips=np.clip((mid+.35*fine-2.0+wear*1.6)*1.8,0,1)*wear
        scratches=np.clip((scratch-2.1)*.65,0,1)*wear
        exposed=np.maximum(chips,scratches)
        rgb=rgb*(1-exposed[:,:,None])+np.array([.50,.52,.53])*exposed[:,:,None]
        metal=exposed; rough=rough*(1-exposed)+.37*exposed; h-=.15*exposed
    elif style=='oak':
        warp=noise(rng,n,(n/55,n/7)); grain=np.sin(2*np.pi*(y*19+.27*warp+.08*np.sin(2*np.pi*x)))
        pores=np.clip((noise(rng,n,(.6,n/30))-1.0),0,1)
        h=.5+.10*grain-.15*pores+.02*fine
        rgb=color*(1+.15*grain[:,:,None]-.16*pores[:,:,None]+.05*broad[:,:,None]); rough+=.06*pores
    elif style=='brushed_steel':
        streak=noise(rng,n,(.55,n/8)); h=.5+.055*streak+.012*fine
        rgb=color*(1+.06*streak[:,:,None]+.035*broad[:,:,None]); rough+=.06*streak
    elif style=='brick':
        row=np.floor(y*8).astype(int); u=(x*4+.5*(row%2))%1; v=(y*8)%1
        dist=np.minimum(np.minimum(u,1-u)*2,np.minimum(v,1-v))
        mask=np.clip((dist-.045)/.08,0,1); mask=np.clip(mask+.025*mid,0,1)
        brick_color=color*(1+.09*broad[:,:,None]+.06*mid[:,:,None]); mortar=np.array([.47,.45,.40])*(1+.08*mid[:,:,None])
        rgb=brick_color*mask[:,:,None]+mortar*(1-mask[:,:,None]); h=.25+.45*mask+.035*mid; ao-=.25*(1-mask); rough=.84-.10*mask+.04*fine
    else:
        h=.5+.06*fine+.045*np.sin(2*np.pi*x*32)*np.sin(2*np.pi*y*32); rough+=.03*fine
    # Physical scale: gradients use the metre width of one texture repeat.
    h=np.clip(h,0,1); dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*n*relief/tile; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*n*relief/tile
    normal=np.stack([-dx,dy,np.ones_like(h)],axis=-1); normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    out=maps(ctx,Image.fromarray(np.uint8(np.clip(rgb,0,1)*255+.5)),gray(rough),gray(metal),gray(ao),Image.fromarray(np.uint8((normal*.5+.5)*255+.5)))
    out.update(tile_m=tile,relief_mm=relief*1000,provenance={'method':'procedural artistic PBR estimate','seed':seed,'style':style})
    return out

RECIPES=[Recipe('material.surface','Multi-scale tileable PBR surfaces with material-specific detail and metric normal scale.',{'style':'concrete/painted_steel/oak/brushed_steel/brick/rubber','size':'64..2048','seed':'integer','color':'optional sRGB RGB','wear':'0..1','tile_m':'metres per repeat','relief_mm':'0..30'},surface)]
