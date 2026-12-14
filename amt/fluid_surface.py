"""Engine-neutral liquid artwork. Periodic spatial fields, not fluid dynamics."""
import numpy as np
from .common import fields, number, vec, require, integer
from scipy.ndimage import map_coordinates, gaussian_filter


def appearance(p):
    fields(p, ('color','secondary_color','opacity','roughness','ior','relief','turbulence','foam','foam_color','crust','crust_color','emission_color','emission_strength','absorption_rgb_m_inv','texture_mix','pattern_scale','flow_stretch','breakup','displacement_m','breakup_mode'))
    color=vec(p.get('color',[.08,.32,.42]),3,'color',0,1)
    breakup_mode=p.get('breakup_mode','patches')
    require(breakup_mode in ('patches','coherent'),'Unknown breakup_mode')
    return dict(**({'breakup_mode':breakup_mode} if 'breakup_mode' in p else {}),color=color,secondary_color=vec(p.get('secondary_color',[.26,.55,.65]),3,'secondary_color',0,1),opacity=number(p.get('opacity',.65),'opacity',0.02,1),roughness=number(p.get('roughness',.12),'roughness',0,1),ior=number(p.get('ior',1.333),'ior',1,3),relief=number(p.get('relief',.045),'relief',0,.3),turbulence=number(p.get('turbulence',.55),'turbulence',0,1),foam=number(p.get('foam',.15),'foam',0,1),foam_color=vec(p.get('foam_color',[.85,.94,1]),3,'foam_color',0,1),crust=number(p.get('crust',0),'crust',0,1),crust_color=vec(p.get('crust_color',[.045,.035,.025]),3,'crust_color',0,1),emission_color=vec(p.get('emission_color',[1,.3,.04]),3,'emission_color',0,1),emission_strength=number(p.get('emission_strength',0),'emission_strength',0,32),breakup=number(p.get('breakup',0),'breakup',0,.95),displacement_m=number(p.get('displacement_m',0),'displacement_m',0,1),texture_mix=number(p.get('texture_mix',.5),'texture_mix',0,1),pattern_scale=integer(p.get('pattern_scale',1),'pattern_scale',1,4),flow_stretch=integer(p.get('flow_stretch',1),'flow_stretch',1,4),absorption_rgb_m_inv=vec(p.get('absorption_rgb_m_inv',[.3,.12,.08]),3,'absorption_rgb_m_inv',0,100))


def u8(a):return np.uint8(np.clip(a,0,1)*255+.5)


def surface_frame(n, phase, style, seed, *, pool=False, wet=None, depth=None,source=None,depth_spacing=None):
    """Periodic UV artwork; linear-data normal/flow/masks, sRGB color and emission tint."""
    phase=phase%1 if not pool else phase
    y,x=np.mgrid[0:n,0:n]/n; rng=np.random.default_rng(seed); ph=rng.uniform(0,2*np.pi,12); tau=2*np.pi
    # Spatially periodic, temporally coherent longitudinal advection. No per-frame random noise.
    v=y-phase if not pool else y; u=x
    t=style['turbulence']; warp=t*.075*np.sin(tau*(2*u-v)+ph[0])
    if pool:warp+=.025*np.sin(tau*phase+ph[1])
    q=(v+warp)*style['pattern_scale'];u=u*style['pattern_scale']*style['flow_stretch']
    # Wrapped multi-scale random fields, evaluated at moving coordinates. Noise is
    # generated once per deterministic seed; grid-wrap preserves exact phase periodicity.
    def band(k,stretch=1.):
        a=rng.normal(size=(k,k));a=gaussian_filter(a,.55,mode='wrap');a/=max(a.std(),1e-8)
        return np.tanh(map_coordinates(a,np.array([q*k*stretch,u*k]),order=3,mode='grid-wrap'))
    coarse=.65*band(7)+.35*np.sin(tau*(2*u+q)+ph[2]);fine=.65*band(19)+.35*np.sin(tau*(11*u+5*q)+ph[5])
    structure=np.clip(.5+.32*coarse+.18*fine,0,1)
    crust=np.clip((coarse-(1-2*style['crust']))*6,0,1) if style['crust'] else np.zeros_like(x);crust=crust*crust*(3-2*crust)
    foam=np.clip((fine+.25*coarse-(1-1.6*style['foam']))*3,0,1)*style['foam']
    if pool and wet is not None:
        from scipy.ndimage import distance_transform_edt
        dist=distance_transform_edt(wet);foam=np.maximum(foam*.4,style['foam']*np.exp(-dist/1.6)*wet)
    rgb=(1-structure[...,None])*style['color']+structure[...,None]*np.asarray(style['secondary_color'])
    if source is not None:
        def sample(a):
            coords=np.array([v*a.shape[0],x*a.shape[1]]);return np.stack([map_coordinates(a[...,k],coords,order=1,mode='grid-wrap') for k in range(a.shape[2])],-1)
        mix=style['texture_mix'];rgb=(1-mix)*rgb+mix*sample(source['basecolor'])
    rgb=rgb*(1-crust[...,None])+np.asarray(style['crust_color'])*crust[...,None]
    rgb=rgb*(1-foam[...,None])+np.asarray(style['foam_color'])*foam[...,None]
    height=style['relief']*(.5*coarse+.17*fine+.3*crust)
    if pool:
        dy,dx=np.gradient(height,1/n)
        if depth is not None:
            gy,gx=np.gradient(depth,*(depth_spacing or (1.,1.)));dx+=gx;dy+=gy
    else:dx=(np.roll(height,-1,1)-np.roll(height,1,1))*n/2;dy=(np.roll(height,-1,0)-np.roll(height,1,0))*n/2
    norm=np.stack([-dx,-dy,np.ones_like(dx)],-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
    if source is not None and 'normal' in source:
        sn=sample(source['normal'])*2-1;norm=(1-mix)*norm+mix*sn;norm/=np.maximum(np.linalg.norm(norm,axis=-1,keepdims=True),1e-10)
    alpha=np.full_like(x,style['opacity']);alpha=np.maximum(alpha,foam)
    em=(.45+.55*structure)*(1-crust)*(1-foam) if style['emission_strength'] else np.zeros_like(x)
    if style['breakup']>0 and not pool:
        if style.get('breakup_mode')=='coherent':
            strand=np.cos(tau*(2*v+.13*np.sin(tau*x+ph[3]))+ph[4])
            field=strand+.18*fine
        else:
            field=coarse+.35*fine
        continuity=np.clip((field+1-2*style['breakup'])*5,0,1)
        alpha*=continuity;em*=continuity;foam*=continuity;crust*=continuity
    if wet is not None:alpha*=wet;em*=wet;foam*=wet;crust*=wet
    return {'color':u8(np.dstack([rgb,alpha])),'normal':u8(norm*.5+.5),'masks':u8(np.stack([foam,crust,em],-1)),'emission':u8(em[...,None]*np.asarray(style['emission_color'])),'ripple':np.clip(.5+.5*(.5*coarse+.17*fine+.3*crust),0,1)}
