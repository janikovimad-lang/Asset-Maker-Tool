"""Parametric industrial assets built from independently named mechanical parts."""
from .common import Recipe, fields, require, vec, integer
from .models import assembly,b,c,part
import math

def industrial(ctx,p):
    fields(p,('style','size','material','accent','origin','detail'),('style',))
    style=p['style']; sizes={'vent_grille':[.8,.5,.08],'control_box':[.6,.8,.25],'pipe_flange':[.36,.1,.36],'tool_cabinet':[.85,1.05,.48]}
    require(style in sizes,'Unknown industrial style'); x,y,z=vec(p.get('size',sizes[style]),3,'size',.04,10)
    m=p.get('material','paint'); a=p.get('accent','steel'); detail=integer(p.get('detail',2),'detail',1,3); parts=[]; sockets={}
    def box(name,sz,pos,mat=m,bevel=None):
        parts.append(b(name,sz,pos,mat,min(sz)*.12 if bevel is None else bevel))
    def cyl(name,r,h,pos,mat=a,rot=None,segments=32):
        parts.append(part(name,'cylinder',pos,mat,radius=r,height=h,rotation=rot or [0,0,0],segments=segments))
    if style=='vent_grille':
        t=min(x,y)*.075; require(z>t*.4,'Grille depth too small')
        for s in (-1,1):
            box(f'rail_h_{s+1}',[x,t,z],[0,y/2+s*(y-t)/2,0]); box(f'rail_v_{s+1}',[t,y-2*t,z],[s*(x-t)/2,y/2,0])
        n=6+detail*3
        for i in range(n):
            yy=t+(i+.5)*(y-2*t)/n
            parts.append(part(f'louver_{i}','box',[0,yy,0],a,size=[x-2*t,(y-2*t)/n*.48,z*.68],bevel=min(z,(y-2*t)/n)*.06,rotation=[-25,0,0]))
        for i in (-1,1):
            for j in (-1,1): cyl(f'fix_{i+1}_{j+1}',t*.22,z*.08,[i*(x-t)/2,y/2+j*(y-t)/2,z*.53],rot=[90,0,0],segments=6)
        sockets['wall']=[0,y/2,-z/2]
    elif style=='control_box':
        box('enclosure',[x,y,z*.86],[0,y/2,-z*.07]); box('door',[x*.94,y*.94,z*.14],[0,y/2,z*.43],a)
        box('display_frame',[x*.69,y*.23,z*.045],[0,y*.73,z*.515],'rubber'); box('display',[x*.60,y*.17,z*.015],[0,y*.73,z*.545],{'name':'display','color':[.025,.09,.12,1],'roughness':.25,'metallic':0})
        for i,col in enumerate(([.15,.58,.21,1],[.8,.49,.06,1],[.7,.09,.06,1])):
            xx=(i-1)*x*.22; cyl(f'button_mount_{i}',x*.067,z*.07,[xx,y*.42,z*.535],rot=[90,0,0]); cyl(f'button_{i}',x*.047,z*.08,[xx,y*.42,z*.60],{'name':f'button_{i}','color':col,'roughness':.4},[90,0,0])
        for i in (-1,1):
            for j in (-1,1): cyl(f'fix_{i+1}_{j+1}',min(x,y)*.014,z*.03,[i*x*.42,y/2+j*y*.42,z*.51],rot=[90,0,0],segments=6)
        box('handle',[x*.05,y*.19,z*.07],[x*.33,y*.23,z*.57],'rubber'); sockets['wall']=[0,y/2,-z/2]
    elif style=='pipe_flange':
        require(abs(x-z)<1e-6,'Flange X and Z must match'); r=x/2; inner=r*.52
        profile=[(inner,0),(r*.96,0),(r,y*.08),(r,y*.92),(r*.96,y),(inner,y)]
        parts.append(part('flange','lathe',[0,0,0],m,profile=profile,segments=64))
        # Bolt heads and nuts are visible, not Boolean-drilled holes.
        for i in range(6+2*detail):
            angle=i*2*math.pi/(6+2*detail); pos=[r*.77*math.cos(angle),y*1.10,r*.77*math.sin(angle)]
            cyl(f'washer_{i}',r*.105,y*.10,[pos[0],y*1.045,pos[2]],segments=24); cyl(f'bolt_{i}',r*.077,y*.16,pos,segments=6)
        sockets={'inlet':[0,0,0],'outlet':[0,y,0]}
    else:
        t=min(x,y,z)*.055; box('body',[x,y*.89,z*.87],[0,y*.49,-z*.045]); box('top',[x,y*.045,z],[0,y*.9775,0],a)
        n=3+detail
        for i in range(n):
            yy=y*.09+(i+.5)*y*.84/n; box(f'drawer_{i}',[x*.94,y*.79/n,z*.1],[0,yy,z*.445],a)
            box(f'pull_{i}',[x*.54,y*.025,z*.08],[0,yy+y*.17/n,z*.53],'rubber')
        for i in (-1,1):
            for j in (-1,1): box(f'foot_{i+1}_{j+1}',[t*2,y*.055,t*2],[i*x*.40,y*.0275,j*z*.37],'rubber')
        sockets['top']=[0,y,0]
    # Map box parts at their material's declared metric repeat size (when available).
    for spec in parts:
        mat=spec['material']
        if spec['shape']=='box' and isinstance(mat,str) and mat in ctx.built:
            tile=ctx.built[mat]['metadata'].get('tile_m')
            if tile is not None: spec['uv_tile_m']=tile
    out=assembly(ctx,{'parts':parts,'origin':p.get('origin','ground'),'sockets':sockets,'collider':'none'})
    out['design_size_m']=[x,y,z]; out['style']=style
    return out

RECIPES=[Recipe('model.industrial','Detailed modular industrial props with individual fasteners, bevels and mounting sockets.',{'style':'vent_grille/control_box/pipe_flange/tool_cabinet','size':'nominal XYZ metres (details can extend)','material':'preset or dependency','accent':'preset or dependency','detail':'1..3','origin':'ground/center/authored'},industrial)]
