"""Export explicit grayscale and channel-packed textures without engine dependencies."""
from PIL import Image
from .common import Recipe, fields, require, integer, number, sha


def channels(ctx,p):
    fields(p,('channels','size','license'),('channels',)); n=integer(p.get('size',512),'size',16,4096); spec=p['channels'];require(isinstance(spec,dict) and set(spec) in ({'R','G','B'},{'R','G','B','A'}),'Provide RGB or RGBA channels')
    inputs={}; imgs=[]
    for key in 'RGBA'[:len(spec)]:
        v=spec[key]
        if isinstance(v,(int,float)) and not isinstance(v,bool):
            im=Image.new('L',(n,n),round(number(v,key,0,1)*255));inputs[key]={'constant':v}
        else:
            fields(v,('file','channel','invert','asset'),('channel',));require(('file'in v)!=('asset'in v),'Provide exactly one file or dependency asset');c=v['channel'];require(c in ('R','G','B','A','L'),'Invalid channel')
            if 'asset' in v:
                dep=ctx.dependency(v['asset']);m=dep['metadata'];require(m['type'] in ('material','texture'),'Dependency must be a material or texture')
                filename=m['maps']['orm'] if m['type']=='material' else m['file'];path=ctx.output.parent/v['asset']/filename;src={'asset':v['asset'],'map':filename,'sha256':sha(path)}
            else:
                require(isinstance(p.get('license'),str) and p['license'].strip(),'Source license required');path=ctx.input(v['file']);src={'file':v['file'],'license':p['license'],'sha256':sha(path)}
            with Image.open(path) as raw:
                require(raw.width==raw.height,'Square channel source required');require(raw.mode in ('L','RGB','RGBA'),'Only 8-bit L/RGB/RGBA data maps are supported');require(c=='L' or c in raw.getbands(),'Requested channel does not exist');im=(raw.convert('L') if c=='L' else raw.getchannel(c)).resize((n,n),Image.Resampling.LANCZOS)
            inv=v.get('invert',False);require(type(inv) is bool,'invert must be bool');im=im.point(lambda x:255-x) if inv else im;inputs[key]={**src,'channel':c,'invert':inv}
        imgs.append(im)
    Image.merge('RGBA' if len(imgs)==4 else 'RGB',imgs).save(ctx.output/'packed.png');return {'type':'texture','file':'packed.png','size':[n,n],'semantic':'custom channel pack','color_space':'linear data; alpha is data, not opacity unless authored as such','channels':inputs}

RECIPES=[Recipe('texture.channels','Pack or invert explicit channels from local images, material ORM/texture dependencies and constants.',{'channels':'RGB or RGBA object; each 0..1 or {file OR asset,channel:R/G/B/A/L,invert?}','size':'16..4096','license':'required for local files'},channels)]
