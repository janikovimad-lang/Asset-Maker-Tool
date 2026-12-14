"""Offline coherent effect textures and particle art. No emitter or runtime simulation."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
from .common import Recipe, fields, integer, number, require
from .images import atlas

def texture(rng,n):
    out=np.zeros((n,n))
    for scale,w in ((.09,.55),(.035,.28),(.012,.13),(.004,.04)):
        a=gaussian_filter(rng.normal(size=(n,n)),max(.5,n*scale),mode='wrap'); out+=w*a/max(a.std(),1e-8)
    return out

def rgba(rgb,alpha):
    return Image.fromarray(np.uint8(np.clip(np.dstack((rgb,alpha)),0,1)*255+.5))

def effect(kind,n,t,noise,phase,loop=False):
    y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
    # Smooth advection through a fixed field instead of independent random frames.
    flow=(np.sin(2*np.pi*t+phase)*.07 if loop else t*.24)
    u=(x+.09*np.sin(y*5+phase+t*2)+flow+1)*n/2; v=(y+1+flow)*n/2
    f=map_coordinates(noise,[v,u],order=1,mode='grid-wrap'); d=np.hypot(x,y)
    fade=1 if loop else np.sin(np.pi*t)**.65
    edge=np.clip((1-np.maximum(abs(x),abs(y)))*15,0,1)
    if kind in ('smoke','dust','steam'):
        r=.40+.48*t if not loop else .72
        # overlapping soft lobes, density detail and directional self-shading proxy
        density=np.zeros_like(x)
        for j in range(7):
            ang=j*2*np.pi/7+phase*.4+t*.6
            cx=.29*r*np.cos(ang); cy=.29*r*np.sin(ang)-.13*t
            q=np.hypot(x-cx,y-cy)/(r*(.80+.13*np.sin(j+phase)))
            density+=np.maximum(0,1-q*q)**2
        density=np.maximum(0,density*(.85+.48*f)-.06) * np.clip((r*1.25-d)/.22,0,1)
        alpha=(1-np.exp(-density*1.55))*fade*edge
        light=np.clip(.68+.20*f-.25*y-.18*np.clip(density,0,1),.18,.98)
        tint={'smoke':[.85,.83,.80],'dust':[.83,.68,.48],'steam':[.97,.98,1]}[kind]
        if kind=='steam': light=np.clip(light+.22,0,1)
        rgb=light[:,:,None]*np.array(tint)
    elif kind=='fire':
        width=.13+.43*np.clip((y+1)/2,0,1)**.7
        sway=.08*np.sin(6*y+phase+4*t)+.07*f
        density=np.clip((1-abs(x+sway)/width)*1.5,0,1)*np.clip((.91-abs(y))/.24,0,1)
        density*=np.clip(.65+.4*f,0,1); alpha=(1-np.exp(-density*3))*fade*edge
        heat=np.clip(density*.8+.28*(y+1)/2,0,1)
        rgb=np.stack([np.ones_like(heat),.07+.91*heat**1.5,.015+.82*heat**4],axis=-1)
    elif kind=='flash':
        radius=.12+.45*t; core=np.exp(-(d/radius)**2*2); halo=np.exp(-(d/(radius*2.2))**2*2)*.24
        alpha=np.clip(core+halo,0,1)*fade*edge; rgb=np.stack([np.ones_like(d),.53+.47*core,.13+.85*core],axis=-1)
    else:
        # irregular expanding pressure ring, transparent center
        radius=.13+.69*t; q=(d-radius+.014*f)/(.023+.022*t)
        alpha=np.exp(-q*q)*fade*(1-.5*t)*edge; rgb=np.broadcast_to([.65,.85,1],(n,n,3))
    return rgba(rgb,alpha)

def cinematic(ctx,p):
    fields(p,('kind','size','frames','columns','padding','fps','seed'),('kind',)); kind=p['kind']
    require(kind in ('smoke','dust','steam','fire','flash','shockwave'),'Unknown effect kind')
    n=integer(p.get('size',192),'size',32,512); count=integer(p.get('frames',24),'frames',4,64); columns=integer(p.get('columns',6),'columns',1,32); pad=integer(p.get('padding',2),'padding',1,16); seed=integer(p.get('seed',0),'seed',0,2**32-1); fps=number(p.get('fps',24),'fps',1,120)
    require((n+2*pad)*columns<=8192 and (n+2*pad)*((count+columns-1)//columns)<=8192,'Atlas exceeds 8192px')
    rng=np.random.default_rng(seed); f=texture(rng,n); phase=rng.uniform(0,6.28)
    frames=[effect(kind,n,i/(count-1),f,phase) for i in range(count)]; frames[0].putalpha(0); frames[-1].putalpha(0)
    out,rect=atlas(frames,pad,columns); out.save(ctx.output/'atlas.png',optimize=True)
    return {'type':'flipbook','file':'atlas.png','frames':rect,'size':list(out.size),'fps':fps,'loop':False,'alpha':'straight','color_space':'sRGB','provenance':{'method':'coherent procedural 2D density art; not a fluid simulation or rendered volume','kind':kind,'seed':seed}}

def particles(ctx,p):
    fields(p,('kind','size','variants','columns','padding','seed'),('kind',)); kind=p['kind']; require(kind in ('spark','ember','debris','dust','smoke'),'Unknown particle kind')
    n=integer(p.get('size',128),'size',32,256); count=integer(p.get('variants',8),'variants',1,32); columns=integer(p.get('columns',4),'columns',1,32); pad=integer(p.get('padding',2),'padding',1,16); seed=integer(p.get('seed',0),'seed',0,2**32-1)
    rng=np.random.default_rng(seed); y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)]; d=np.hypot(x,y); angle=np.arctan2(y,x); frames=[]
    for i in range(count):
        phase=rng.uniform(0,6.28); f=texture(rng,n)
        if kind in ('dust','smoke'):
            im=effect(kind,n,.55,f,phase); frames.append(im); continue
        if kind=='spark':
            w=rng.uniform(.025,.065); alpha=np.exp(-((x/w)**2+(y/.68)**2)*2)*np.clip((.90-abs(y))/.20,0,1); rgb=np.broadcast_to([1,.80,.41],(n,n,3))
        else:
            radius=rng.uniform(.36,.63)*(1+.17*np.sin(angle*5+phase)+.12*np.cos(angle*3-phase)); alpha=np.clip((radius-d)*n/3,0,1)
            if kind=='ember':
                heat=np.clip(.52+.3*f-.4*d,0,1); rgb=np.stack([.72+.28*heat,.05+.85*heat**2,.01+.4*heat**4],axis=-1); alpha=np.maximum(alpha,np.exp(-d*d*13)*.24)
            else:
                light=np.clip(.48+.15*f-.23*y,.16,.85); rgb=light[:,:,None]*np.array([.88,.81,.72])
        frames.append(rgba(rgb,alpha*np.clip((1-np.maximum(abs(x),abs(y)))*15,0,1)))
    out,rect=atlas(frames,pad,columns); out.save(ctx.output/'atlas.png',optimize=True)
    return {'type':'sprite_atlas','file':'atlas.png','size':list(out.size),'sprites':[{**r,'name':f'{kind}_{i:02}','pivot_normalized':[.5,.5]} for i,r in enumerate(rect)],'alpha':'straight','color_space':'sRGB','provenance':{'method':'procedural particle artwork only','seed':seed,'kind':kind}}

RECIPES=[Recipe('vfx.coherent','Temporally coherent one-shot smoke, dust, steam, fire, flash and shockwave texture atlas.',{'kind':'smoke/dust/steam/fire/flash/shockwave','size':'32..512','frames':'4..64','columns':'1..32','padding':'1..16','fps':'1..120','seed':'integer'},cinematic),Recipe('particle.atlas','Independent particle sprite variants; no emitter or simulation.',{'kind':'spark/ember/debris/dust/smoke','size':'32..256','variants':'1..32','columns':'1..32','padding':'1..16','seed':'integer'},particles)]
