"""Architectural modules and functional-profile hard-surface geometry."""
import numpy as np
from .common import Recipe, fields, require, number, integer, vec
from .geometry import box, rotation_xyz
from .mesh_tools import prism, annulus
from .model_output import publish_parts


def profile(ctx,p):
    fields(p,('style','size','thickness','polygon','material','origin','tile_m'))
    style=p.get('style','i_beam');x,y,z=vec(p.get('size',[.24,2.4,.36]),3,'size',.01,100)
    t=number(p.get('thickness',min(x,z)*.12),'thickness',.001,min(x,z)*.45)
    a,b=x/2,z/2;c=t/2
    if style=='i_beam': poly=[[-a,-b],[a,-b],[a,-b+t],[c,-b+t],[c,b-t],[a,b-t],[a,b],[-a,b],[-a,b-t],[-c,b-t],[-c,-b+t],[-a,-b+t]]
    elif style=='channel':poly=[[-a,-b],[a,-b],[a,-b+t],[-a+t,-b+t],[-a+t,b-t],[a,b-t],[a,b],[-a,b]]
    elif style=='angle':poly=[[-a,-b],[a,-b],[a,-b+t],[-a+t,-b+t],[-a+t,b],[-a,b]]
    elif style=='custom':poly=p['polygon']
    else:raise ValueError('Unknown profile style')
    mesh=prism(poly,y,p.get('tile_m',1))
    return publish_parts(ctx,p,[[('profile',mesh,p.get('material','steel'),[0,0,0])]],{'end_a':[0,-y/2,0],'end_b':[0,y/2,0]}, {'style':style,'limitations':['Custom polygon must be simple, no holes. Cross-section dimensions are authored in XZ.']})


def gear(ctx,p):
    fields(p,('teeth','radius','bore_radius','thickness','tooth_depth','material','origin','tile_m'))
    n=integer(p.get('teeth',24),'teeth',8,96);r=number(p.get('radius',.25),'radius',.02,10);depth=number(p.get('tooth_depth',r*.12),'tooth_depth',r*.02,r*.30)
    bore=number(p.get('bore_radius',r*.25),'bore_radius',.001,(r-depth)*.8);h=number(p.get('thickness',.05),'thickness',.001,10)
    # Trapezoidal teeth with root gaps and solid annular cross-section, not a precision involute.
    a=[];rr=[]
    for j in range(n):
        for t,rad in ((0,r-depth),(.19,r-depth),(.36,r),(.64,r),(.81,r-depth)):
            a.append((j+t)*2*np.pi/n);rr.append(rad)
    a=np.array(a);unit=np.column_stack([np.cos(a),np.sin(a)]);mesh=annulus(unit*np.array(rr)[:,None],unit*bore,h,p.get('tile_m',1))
    return publish_parts(ctx,p,[[('gear',mesh,p.get('material','steel'),[0,0,0])]],{'shaft_a':[0,-h/2,0],'shaft_b':[0,h/2,0]}, {'style':'spur_gear_visual','teeth':n,'bore_radius_m':bore,'limitations':['Visual trapezoidal teeth, not an engineering-grade involute gear or manufacturing specification.']})


def architecture(ctx,p):
    fields(p,('style','size','opening','steps','segments','material','accent','origin','tile_m'),('style',))
    style=p['style']; x,y,z=vec(p.get('size',[2.4,2.6,.24]),3,'size',.05,100);tile=number(p.get('tile_m',1),'tile_m',.01,100)
    mat=p.get('material',{'name':'concrete','color':[.42,.40,.37,1],'roughness':.92});accent=p.get('accent',mat);parts=[];sockets={}
    def add(name,size,pos,m=mat):parts.append((name,box(size,0,1,tile),m,pos))
    if style=='doorway':
        w,h=vec(p.get('opening',[x*.46,y*.79]),2,'opening',.02,100);require(w<x-.02 and h<y-.02,'Opening must fit wall')
        for sign in (-1,1):add(f'jamb_{sign+1}',[(x-w)/2,h,z],[sign*(x+w)/4,h/2,0])
        add('lintel',[x,y-h,z],[0,(y+h)/2,0]);sockets={'opening_floor':[0,0,0],'opening_top':[0,h,0],'left_join':[-x/2,0,0],'right_join':[x/2,0,0]}
    elif style=='stairs':
        n=integer(p.get('steps',10),'steps',2,64);require(y/n>=.001 and z/n>=.001,'Steps too small')
        # Single continuous solid zig-zag outline with underside; no overlapping boxes.
        poly=[[-z/2,0],[z/2,0],[z/2,y]]
        for i in range(n-1,-1,-1):
            poly.append([-z/2+i*z/n,(i+1)*y/n]);
            if i:poly.append([-z/2+i*z/n,i*y/n])
        # prism XZ -> world ZY; extrusion along X, proper rotation cyclic.
        mesh=prism(poly,x,tile).rotated(np.array([[0,1,0],[0,0,1],[1,0,0]]))
        parts.append(('stairs',mesh,mat,[0,0,0]));sockets={'bottom':[0,0,-z/2],'top':[0,y,z/2]}
    elif style=='arch':
        r=x*.5;t=number(p.get('opening',[r*.22])[0],'ring thickness',.01,r*.8);inner=r-t;rise=y-r;require(rise>.01,'Arch height must exceed outer radius')
        n=integer(p.get('segments',13),'segments',5,41)
        for s in (-1,1):add(f'pier_{s+1}',[t,rise,z],[s*(r-t/2),rise/2,0])
        # XY arch stones formed in XZ and rotated into XY; narrow mortar joints.
        for j in range(n):
            a=(j+.012)*np.pi/n;b=(j+.988)*np.pi/n;ang=np.linspace(a,b,5)
            poly=np.vstack([np.column_stack([r*np.cos(ang),r*np.sin(ang)]),np.column_stack([inner*np.cos(ang[::-1]),inner*np.sin(ang[::-1])])])
            mesh=prism(poly,z,tile).rotated(rotation_xyz([-90,0,0]));parts.append((f'voussoir_{j}',mesh,accent,[0,rise,0]))
        sockets={'left_foot':[-r+t/2,0,0],'right_foot':[r-t/2,0,0],'crown':[0,y,0]}
    else:raise ValueError('Unknown architecture style')
    return publish_parts(ctx,p,[parts],sockets,{'style':style,'design_size_m':[x,y,z],'limitations':['Architectural visual module; no structural engineering certification.']})

RECIPES=[Recipe('model.profile','Solid concave profile extrusion for I-beam/channel/angle or custom outline.',{'style':'i_beam/channel/angle/custom','size':'XYZ m, Y extrusion','thickness':'m','polygon':'custom simple XZ polygon','tile_m':'m','material':'preset/dependency','origin':'ground/center/authored'},profile),Recipe('model.gear','Visual spur gear with true bore and trapezoidal teeth.',{'teeth':'8..96','radius':'m','bore_radius':'m','thickness':'m','tooth_depth':'m','material':'preset/dependency','origin':'ground/center/authored','tile_m':'m'},gear),Recipe('model.architecture','Modular doorway, solid stair or segmented masonry arch.',{'style':'doorway/stairs/arch','size':'XYZ metres','opening':'door [width,height] or arch [ring thickness]','steps':'2..64','segments':'5..41','material':'preset/dependency','accent':'preset/dependency','origin':'ground/center/authored','tile_m':'m'},architecture)]
