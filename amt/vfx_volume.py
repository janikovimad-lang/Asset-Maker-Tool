"""Publish simulated 3D gas as neutral PNG flipbooks, no engine dependencies."""
import numpy as np
from .common import Recipe,fields,integer,number,require
from .images import atlas
from .volume_fields import simulate
from .volume_render import render_volume


def volume(ctx,p):
    fields(p,('kind','grid','size','frames','columns','padding','fps','seed','duration','substeps','turbulence','extinction','views','emission_gain','emission'),('kind',))
    kind=p['kind']; require(kind in ('smoke','plume','steam','dust','fire','explosion'),'Unknown volume kind')
    n=integer(p.get('grid',48),'grid',24,96); size=integer(p.get('size',192),'size',32,512)
    count=integer(p.get('frames',24),'frames',4,64); cols=integer(p.get('columns',6),'columns',1,32); pad=integer(p.get('padding',4),'padding',1,16)
    fps=number(p.get('fps',24),'fps',1,120); seed=integer(p.get('seed',0),'seed',0,2**32-1)
    duration=number(p.get('duration',2),'duration',.3,5); subs=integer(p.get('substeps',3),'substeps',1,12)
    turbulence=number(p.get('turbulence',1),'turbulence',0,3); ext=number(p.get('extinction',7),'extinction',.5,20)
    gain=number(p.get('emission_gain',1),'emission_gain',0,4); emission=p.get('emission',kind in ('fire','explosion')); require(type(emission)==bool,'emission must be boolean')
    views=p.get('views',['front']); require(isinstance(views,list) and 1<=len(views)<=3 and all(v in ('front','side','back') for v in views) and len(set(views))==len(views),'Invalid views')
    require((n**3)*count*subs<=180_000_000,'Simulation work limit exceeded; lower grid/frames/substeps')
    require((size+2*pad)*cols<=8192 and (size+2*pad)*((count+cols-1)//cols)<=8192,'Atlas exceeds 8192px')
    require(count*size*size*len(views)*(2 if emission else 1)<=40_000_000,'Frame memory budget exceeded')
    require(duration/((count-1)*subs)<=.15,'Time step > .15; increase substeps or frame count')
    frames={v:[] for v in views}; em={v:[] for v in views}; mass=[]
    for i,g in enumerate(simulate(kind,n,seed,count,subs,duration,turbulence)):
        t=i/(count-1); fade=min(1.,max(0.,(1-t)/.22))
        mass.append(round(float(g.density.sum()),5))
        for v in views:
            a,b=render_volume(g.density,g.heat,kind,size,ext,fade,v,gain,g.detail)
            frames[v].append(a)
            if emission: em[v].append(b)
    outputs={}
    for k,v in enumerate(views):
        out,rect=atlas(frames[v],pad,cols); file='atlas.png' if k==0 else f'atlas_{v}.png'; out.save(ctx.output/file)
        item={'file':file}
        if emission:
            e,_=atlas(em[v],pad,cols); fn='emission.png' if k==0 else f'emission_{v}.png'; e.convert('RGB').save(ctx.output/fn); item['emission']=fn
        outputs[v]=item
    return {'type':'flipbook','file':outputs[views[0]]['file'],'frames':rect,'size':list(out.size),'fps':fps,'loop':False,'alpha':'straight','color_space':'sRGB','pivot_normalized':[.5,.5], 'views':outputs,'emission_encoding':'LDR sRGB encoded integrated emission, additive layer; beauty already includes emission; do not blindly add both', 'simulation':{'grid':[n]*3,'duration_art_units':duration,'substeps':subs,'density_sum':mass},'provenance':{'method':'offline 3D Eulerian gas advection and pressure projection; approximate buoyancy, artistic forcing and emission/absorption rendering; not calibrated CFD or combustion','kind':kind,'seed':seed}}

RECIPES=[Recipe('vfx.volume','Offline 3D gas simulation and volume-rendered smoke, plume, steam, dust, fire or explosion; PNG atlas.',{'kind':'smoke/plume/steam/dust/fire/explosion','grid':'24..96','size':'32..512','frames':'4..64','columns':'1..32','padding':'1..16','fps':'1..120','seed':'integer','duration':'.3..5 art units','substeps':'1..12','turbulence':'0..3','extinction':'.5..20','views':'front/side/back list','emission_gain':'0..4','emission':'boolean'},volume)]
