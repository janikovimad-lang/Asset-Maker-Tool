"""Offline electric arcs and shaded particle sprite variants."""
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw
from .common import Recipe,fields,integer,number,require,vec
from .images import atlas
from .volume_render import rgba_image,srgb_to_linear

def export(ctx,frames,cols,pad,fps=None,loop=False,extra=None):
    out,rect=atlas(frames,pad,cols);out.save(ctx.output/'atlas.png')
    m={'file':'atlas.png','size':list(out.size),'alpha':'straight','color_space':'sRGB'}
    if fps is None:m.update(type='sprite_atlas',sprites=[{**r,'name':f'variant_{i:02}','pivot_normalized':[.5,.5]} for i,r in enumerate(rect)])
    else:m.update(type='flipbook',frames=rect,fps=fps,loop=loop,pivot_normalized=[.5,.5])
    return {**m,**(extra or {})}

def check(n,count,c,p):
    require((n+2*p)*c<=8192 and (n+2*p)*((count+c-1)//c)<=8192 and n*n*count<=20_000_000,'Atlas budget exceeded')

def dims(p,default=192):
    return integer(p.get('size',default),'size',32,512),integer(p.get('columns',6),'columns',1,32),integer(p.get('padding',4),'padding',1,16),integer(p.get('seed',0),'seed',0,2**32-1)

def electric(ctx,p):
    fields(p,('size','frames','columns','padding','seed','fps','branches','color','loop'))
    n,c,pad,seed=dims(p);count=integer(p.get('frames',24),'frames',4,64);check(n,count,c,pad)
    fps=number(p.get('fps',24),'fps',1,120);b=integer(p.get('branches',5),'branches',0,12);tint=np.array(vec(p.get('color',[.2,.5,1]),3,'color',0,1));loop=p.get('loop',True);require(type(loop)==bool,'loop must be boolean')
    rng=np.random.default_rng(seed);u=np.linspace(0,1,31);phase=rng.uniform(0,2*np.pi,(3,31));jitter=gaussian_filter(rng.normal(size=31),.65);jitter*=.11/max(jitter.std(),.01)
    idx=rng.integers(5,25,b);sign=rng.choice([-1,1],b);length=rng.uniform(.09,.24,b);frames=[]
    yy,xx=np.indices((n,n));edge=np.clip(np.minimum.reduce([yy,xx,n-1-yy,n-1-xx])/(n*.035),0,1)
    for i in range(count):
        t=i/count if loop else i/(count-1);a=2*np.pi*t
        y=.5+(jitter+.055*np.sin(a+phase[0])+.028*np.cos(2*a+phase[1]))*np.sin(np.pi*u)**.6;pts=np.column_stack([.07+.86*u,y]);scale=n*2
        mask=Image.new('L',(scale,scale));d=ImageDraw.Draw(mask);d.line([tuple(v*scale) for v in pts],fill=255,width=max(2,n//65))
        for j,s,L in zip(idx,sign,length):
            q=np.linspace(0,1,7);o=pts[j];path=np.clip(np.column_stack([o[0]+q*L*.64,o[1]+s*q*L+np.sin(q*15+phase[2,j]+a)*q*.035]),.04,.96);d.line([tuple(v*scale) for v in path],fill=180,width=max(1,n//110))
        core=np.asarray(mask.resize((n,n),Image.Resampling.LANCZOS),dtype=np.float32)/255;glow=gaussian_filter(core,max(1,n*.018))*4;halo=gaussian_filter(core,max(1,n*.045))*3
        alpha=np.clip((core+glow*.85+halo*.5)*(.78+.22*np.cos(a*3+phase[0,0]))*(1 if loop else np.sin(np.pi*t)**.6),0,1)*edge
        rgb=np.clip(tint+core[...,None]*(1-tint)*.95,0,1);frames.append(rgba_image(srgb_to_linear(rgb)*alpha[...,None],alpha,n))
    return export(ctx,frames,c,pad,fps,loop,{'provenance':{'method':'periodic branched arc artwork; not electrical simulation','seed':seed}})

def particle(ctx,p):
    fields(p,('kind','size','variants','columns','padding','seed'),('kind',));kind=p['kind'];require(kind in ('stone','metal','ember','ash','spark','droplet'),'Unknown particle kind')
    n,c,pad,seed=dims(p,128);count=integer(p.get('variants',12),'variants',1,32);check(n,count,c,pad);rng=np.random.default_rng(seed);y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)];frames=[]
    for i in range(count):
        theta=rng.uniform(-np.pi,np.pi);u=x*np.cos(theta)+y*np.sin(theta);v=-x*np.sin(theta)+y*np.cos(theta)
        if kind=='spark':
            a=np.exp(-((u/rng.uniform(.025,.055))**2+(v/rng.uniform(.45,.8))**2)*2);a=np.clip(a+.7*gaussian_filter(a,n*.028),0,1);rgb=np.broadcast_to([1,.73,.32],(n,n,3))
        else:
            q=np.arctan2(v,u);r=np.hypot(u,v*rng.uniform(1,1.7));radius=rng.uniform(.48,.73)*(1+.12*np.sin(q*3+theta)+.12*np.cos(q*5-theta)+.07*np.sin(q*8))
            if kind=='droplet':radius=.56*(1+.1*np.sin(q));r=np.hypot(u,v*1.35)
            a=np.clip((radius-r)*n/2,0,1);f=gaussian_filter(rng.normal(size=(n,n)),max(.5,n*.025));f/=max(f.std(),1e-6)
            h=np.sqrt(np.clip(1-(r/radius)**2,0,1))*(.5 if kind!='metal' else .23)+.035*f*a;dy,dx=np.gradient(h,2/n);light=np.clip((.46*dx+.62*dy+.64)/np.sqrt(dx*dx+dy*dy+1),0,1)
            tint={'stone':[.64,.58,.49],'metal':[.72,.79,.86],'ember':[1,.33,.06],'ash':[.44,.42,.39],'droplet':[.55,.76,.88]}[kind];rgb=np.clip((.19+.81*light)[...,None]*np.array(tint)*(1+.13*f[...,None]),0,1)
            if kind=='ember':
                heat=np.clip(.55+.22*f-.38*r,0,1);rgb=np.stack([.45+.55*heat,.035+.70*heat**2,.008+.29*heat**4],-1);a=np.maximum(a,.12*np.exp(-r*r*5))
            elif kind=='metal':rgb=np.clip(rgb+light[...,None]**12*.45,0,1)
            elif kind=='ash':a*=np.clip(.65+.22*f,.15,1)
            elif kind=='droplet':
                # Smooth dielectric droplet: analytical front normal, Fresnel rim,
                # broad environment reflection and small off-axis specular glint.
                rr=np.clip(r/radius,0,1);nz=np.sqrt(1-rr**2)
                nx=u/radius;ny=1.35*v/radius
                fresnel=.035+.965*(1-nz)**5
                spec=np.clip(-.43*nx-.5*ny+.75*nz,0,1)**36
                band=np.exp(-((ny+.32)/.16)**2)*.38
                rgb=np.clip(np.array([.22,.47,.65])*(.42+.45*nz[...,None])+fresnel[...,None]*np.array([.45,.65,.82])+spec[...,None]*.95+band[...,None],0,1)
                a*=np.clip(.16+.65*fresnel+.55*spec+.32*band,0,1)
        a*=np.clip((1-np.maximum(abs(x),abs(y)))*15,0,1);frames.append(rgba_image(srgb_to_linear(rgb)*a[...,None],a,n))
    return export(ctx,frames,c,pad,extra={'provenance':{'method':'shaded sprite artwork; not physical particles','kind':kind,'seed':seed}})

RECIPES=[Recipe('vfx.electric','Coherent branching arc flipbook with core/glow and optional cyclic motion.',{'size':'32..512','frames':'4..64','columns':'1..32','padding':'1..16','seed':'integer','fps':'1..120','branches':'0..12','color':'RGB 0..1','loop':'boolean'},electric),Recipe('particle.detail','Shaded stone, metal, ember, ash, spark and droplet sprite variations.',{'kind':'stone/metal/ember/ash/spark/droplet','size':'32..512','variants':'1..32','columns':'1..32','padding':'1..16','seed':'integer'},particle)]
