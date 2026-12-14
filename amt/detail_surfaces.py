"""Multi-scale periodic authoring; profiles are artistic estimates, not scans."""
import numpy as np
from .common import Recipe, fields, integer, number, vec, require
from .material_fields import Surface, periodic_noise, smoothstep, srgb_to_linear

PROFILES={
    'rusted_steel':([.48,.49,.48],.37,.004), 'plaster':([.66,.63,.56],.86,.003),
    'asphalt':([.17,.18,.18],.90,.006), 'cobblestone':([.43,.40,.36],.80,.018),
    'ceramic_tiles':([.50,.65,.63],.27,.004), 'wood_planks':([.45,.29,.15],.64,.004),
    'slate':([.25,.28,.30],.79,.009), 'painted_metal':([.20,.36,.33],.43,.002),
}


def cells(rng,x,y,count):
    """Periodic jittered cell field with first/second closest distances."""
    offsets=rng.uniform(.18,.82,(count,count,2)); values=rng.uniform(-1,1,(count,count))
    u=x*count; v=y*count; ix=np.floor(u).astype(int); iy=np.floor(v).astype(int)
    d1=np.full(x.shape,np.inf,dtype=np.float32); d2=d1.copy(); val=np.zeros_like(x)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            j=(iy+dy)%count; i=(ix+dx)%count
            d=(u-ix-dx-offsets[j,i,0])**2+(v-iy-dy-offsets[j,i,1])**2
            replace=d<d1; d2=np.where(replace,d1,np.minimum(d2,d)); val=np.where(replace,values[j,i],val); d1=np.minimum(d1,d)
    return np.sqrt(d1),np.sqrt(d2)-np.sqrt(d1),val


def _generate_detail(p):
    fields(p,('style','size','seed','color','tile_m','relief_mm','wear','cells'),('style',))
    style=p['style']; require(style in PROFILES,'Unknown detailed surface')
    n=integer(p.get('size',512),'size',64,2048); seed=integer(p.get('seed',0),'seed',0,2**32-1)
    color,r,depth=PROFILES[style]; color=np.array(vec(p.get('color',color),3,'color',0,1),dtype=np.float32)
    tile=number(p.get('tile_m',1),'tile_m',.05,20); relief=number(p.get('relief_mm',depth*1000),'relief_mm',0,100)/1000
    wear=number(p.get('wear',.5),'wear',0,1); count=integer(p.get('cells',6),'cells',2,24)
    rng=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n].astype(np.float32)/n
    broad=periodic_noise(rng,n,max(1,n/22)); mid=periodic_noise(rng,n,max(.6,n/95)); fine=periodic_noise(rng,n,.55)
    h=.5+.09*mid+.025*fine; rough=np.full((n,n),r,dtype=np.float32)+.025*mid; metal=np.zeros_like(h); ao=np.ones_like(h)
    rgb=color*(1+.075*broad[:,:,None]+.025*mid[:,:,None])
    if style in ('rusted_steel','painted_metal'):
        streak=periodic_noise(rng,n,.5,max(1,n/18)); edge=smoothstep(.35,1.15,.85*broad+.45*mid+(wear-.5)*2)
        scratch=smoothstep(1.7,2.7,streak)*wear; bare=np.maximum(edge,scratch)
        if style=='rusted_steel':
            rust=bare; tone=smoothstep(-1,1,mid+.3*fine)
            oxide=np.array([.18,.065,.028])*(1-tone[:,:,None])+np.array([.55,.23,.09])*tone[:,:,None]
            rgb=rgb*(1-rust[:,:,None])+oxide*rust[:,:,None]; metal=1-rust; rough=.30+.55*rust+.035*fine; h=.35+.27*rust+.055*mid+.025*fine;ao-=.12*rust
        else:
            rgb=rgb*(1-bare[:,:,None])+np.array([.53,.55,.57])*bare[:,:,None];metal=bare;rough=.43-.12*bare+.03*mid;h-=.28*bare;ao-=.06*bare
    elif style=='plaster':
        pores=smoothstep(1.1,2.7,mid+.65*fine); h=.5+.07*broad+.08*mid-.32*pores; rgb*=1-(.17*pores)[:,:,None];ao-=.25*pores
    elif style=='asphalt':
        d,edge,val=cells(rng,x,y,min(96,count*10))
        # Irregular aggregate islands in a continuous bitumen matrix, not a tiled cell network.
        aggregate=periodic_noise(rng,n,max(.7,n/220)); radius=.30+.12*val
        stone=1-smoothstep(radius-.08,radius+.12,d+.085*mid); stone=np.maximum(stone*.8,smoothstep(.7,1.9,aggregate)*.6)
        shade=np.clip(.24+.14*val+.045*mid+.05*fine,.05,.52)
        binder=color*(.72+.09*broad[:,:,None]+.07*fine[:,:,None]);rgb=binder*(1-stone[:,:,None])+shade[:,:,None]*stone[:,:,None]
        h=.36+.27*stone+.09*aggregate+.045*fine;ao-=.16*(1-stone)*smoothstep(.2,1.5,-mid);rough=.92-.10*stone+.035*fine
    elif style=='cobblestone':
        d,edge,val=cells(rng,x,y,count); stone=smoothstep(.055,.20,edge+.025*mid); stone_col=color*(1+.23*val[:,:,None]+.10*mid[:,:,None]); grout=np.array([.18,.16,.13])*(1+.15*mid[:,:,None]);rgb=stone_col*stone[:,:,None]+grout*(1-stone[:,:,None]);h=.10+stone*(.64+.10*val+.08*mid)+.025*fine;ao-=.40*(1-stone);rough=.83+.06*val
    elif style=='ceramic_tiles':
        u=(x*count)%1; v=(y*count)%1; edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v)); mask=smoothstep(.018,.056,edge+.005*mid)
        ids=(np.floor(y*count).astype(int),np.floor(x*count).astype(int)); var=rng.uniform(-.10,.10,(count,count))[ids]
        rgb=color*(1+var[:,:,None]+.025*broad[:,:,None])*mask[:,:,None]+np.array([.32,.30,.27])*(1-mask[:,:,None]);h=.12+.65*mask+.018*mid;rough=.72*(1-mask)+r*mask+.025*broad;ao-=.28*(1-mask)
    elif style=='wood_planks':
        require(count%2==0,'Staggered wood planks require an even cells count for periodic tiling')
        row=np.floor(y*count).astype(int); v=(y*count)%1; u=(x*2+.5*(row%2))%1; edge=np.minimum(np.minimum(v,1-v),np.minimum(u,1-u)*2); mask=smoothstep(.012,.035,edge)
        warp=periodic_noise(rng,n,n/45,n/9); long=periodic_noise(rng,n,max(.65,n/210),n/18)
        # Local periodic knot distortions: rings bend around an elliptical core.
        knot=np.zeros_like(x); bend=np.zeros_like(x)
        for _ in range(max(2,count//2)):
            kx,ky=rng.random(2); dx=(x-kx+.5)%1-.5;dy=(y-ky+.5)%1-.5
            g=np.exp(-((dx/.065)**2+(dy/.024)**2));bend+=dy*g*2.7;knot=np.maximum(knot,np.exp(-((dx/.018)**2+(dy/.007)**2)))
        phase=(y+bend)*count*9+.58*warp+.24*long+.23*np.sin(2*np.pi*x)
        growth=np.sin(2*np.pi*phase);grain=.52*growth+.28*long+.20*np.sin(2*np.pi*(phase*2+.15*mid))
        pores=smoothstep(.7,2.4,periodic_noise(rng,n,.6,n/27)); var=rng.uniform(-.18,.18,count)[row]
        rgb=color*(1+.19*grain[:,:,None]-.19*pores[:,:,None]-.38*knot[:,:,None]+var[:,:,None]+.07*broad[:,:,None]);rgb=rgb*mask[:,:,None]+np.array([.09,.06,.035])*(1-mask[:,:,None]);h=.13+mask*(.53+.04*grain-.10*pores-.08*knot)+.018*fine;ao-=.36*(1-mask)+.10*pores;rough+=.09*pores
    else:
        warp=periodic_noise(rng,n,n/35,n/12); strata=np.sin(2*np.pi*(y*count*3+.4*warp)); split=smoothstep(.5,.95,strata+.2*mid); h=.4+.2*split+.10*mid+.02*fine;rgb*=1+(.15*split-.07*mid)[:,:,None];ao-=.14*(1-split)
    # Relief sets the total physical height range, independent of resolution.
    h=(h-h.min())/max(float(np.ptp(h)),1e-8)*relief
    settings = {'method':'procedural artistic PBR estimate','style':style,'seed':seed}
    return Surface(srgb_to_linear(rgb),rough,metal,ao,h), tile, settings, relief*1000


def detail(ctx,p):
    surface, tile, settings, relief_mm = _generate_detail(p)
    return surface.publish(ctx,tile,settings,relief_mm=relief_mm,
                           seam_strategy='periodic noise and cell patterns; opposite pixel centers are adjacent, not duplicates')

RECIPES=[Recipe('material.detail','Periodic multi-scale PBR with physical 16-bit relief and material-specific structures.',{'style':'/'.join(PROFILES),'size':'64..2048','seed':'integer','color':'optional sRGB RGB','tile_m':'metres','relief_mm':'0..100','wear':'0..1','cells':'2..24'},detail)]
