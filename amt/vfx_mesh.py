"""Static, UV-ready geometric VFX substrates; no shader or emitter runtime."""
import numpy as np
from .common import Recipe,fields,require,number,integer,vec
from .geometry import Mesh
from .glb import Writer,inspect


def ring_mesh(radius,width,segments):
    a=np.linspace(0,2*np.pi,segments+1);p=[];uv=[];f=[]
    for i,t in enumerate(a):
        for v,r in enumerate((radius-width/2,radius+width/2)):
            p.append([r*np.cos(t),0,r*np.sin(t)]);uv.append([i/segments,v])
        if i<segments:
            j=2*i;f.extend([(j,j+2,j+1),(j+1,j+2,j+3)])
    return Mesh(np.array(p),np.tile([0.,1.,0.],(len(p),1)),np.array(uv),np.array(f)).validate()


def ribbon_mesh(points,width):
    q=np.asarray(points,float);d=np.diff(q,axis=0);length=np.linalg.norm(d,axis=1);require(np.min(length)>1e-5,'Duplicate ribbon points')
    unit=d/length[:,None];t=np.vstack([unit[0],unit[:-1]+unit[1:],unit[-1]]);norm=np.linalg.norm(t,axis=1);require(norm.min()>1e-5,'Ribbon cannot reverse direction')
    t/=norm[:,None];side=np.column_stack([-t[:,1],t[:,0]])*width*.5;u=np.r_[0,np.cumsum(length)]/length.sum();p=[];uv=[];f=[]
    for i in range(len(q)):
        for k,s in enumerate((-1,1)):
            x,y=q[i]+s*side[i];p.append([x,y,0]);uv.append([u[i],k])
        if i<len(q)-1:
            j=2*i;f.extend([(j,j+2,j+1),(j+1,j+2,j+3)])
    return Mesh(np.array(p),np.tile([0.,0.,1.],(len(p),1)),np.array(uv),np.array(f)).validate()


def mesh(ctx,p):
    fields(p,('style','radius','width','segments','points','color'),('style',));style=p['style'];require(style in ('ring','ribbon'),'Unknown VFX mesh style');w=number(p.get('width',.15),'width',.001,100)
    if style=='ring':
        r=number(p.get('radius',1),'radius',.01,100);require(w<2*r,'Width must be less than diameter');m=ring_mesh(r,w,integer(p.get('segments',64),'segments',8,256))
    else:
        q=p.get('points',[[-1,0],[0,.25],[1,0]]);require(isinstance(q,list) and 2<=len(q)<=256,'2..256 ribbon points');m=ribbon_mesh([vec(v,2,'XY point') for v in q],w)
    writer=Writer();writer.add(style,m,{'name':'vfx_placeholder','color':vec(p.get('color',[.6,.8,1,.65]),4,'color',0,1),'roughness':1,'alpha_mode':'BLEND'});writer.write(ctx.output/'model.glb');metrics=inspect(ctx.output/'model.glb')
    return {'type':'model','file':'model.glb','units':'m','up':'+Y','front':'+Z','handedness':'right','origin':'authored','bounds':metrics['bounds'],'metrics':metrics,'style':style,'uv_semantics':'U along circumference/centerline, V across width','limitations':['Open two-sided surface, not a closed solid or collider. Placeholder material only. No shader, animation, or engine integration.']}

RECIPES=[Recipe('vfx.mesh','Static UV-mapped ring or planar ribbon substrate, GLB.',{'style':'ring/ribbon','radius':'m','width':'m','segments':'8..256','points':'2..256 XY metre points for ribbon','color':'RGBA 0..1'},mesh)]
