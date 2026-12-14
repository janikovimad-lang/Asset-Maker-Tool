"""Static botanical authoring: curved wood, fronds, caps and foliage LODs."""
import numpy as np
from .common import Recipe, fields, require, integer, number
from .geometry import Mesh, lathe
from .organic import combine
from .custom_mesh import mesh_from_arrays
from .model_output import publish_parts

BARK={'name':'bark','color':[.20,.105,.052,1],'roughness':.95}
GREEN={'name':'foliage','color':[.11,.29,.055,1],'roughness':.85}
LIGHT={'name':'new_growth','color':[.23,.40,.09,1],'roughness':.82}
DARK={'name':'shade_leaves','color':[.055,.16,.032,1],'roughness':.88}

def unit(v):
    n=np.linalg.norm(v); require(n>1e-10,'Zero direction'); return np.asarray(v)/n

def curved_tube(path, radii, sides=10, tile=1):
    """Closed tapered sweep with transported frames, UV seam and separate cap normals."""
    path=np.asarray(path,float); radii=np.asarray(radii,float)
    require(path.ndim==2 and path.shape[1]==3 and len(path)>=2 and radii.shape==(len(path),) and np.isfinite(path).all() and np.isfinite(radii).all() and (radii>0).all(),'Invalid sweep')
    sides=integer(sides,'sides',5,64); tile=number(tile,'tile',.001,100)
    lengths=np.linalg.norm(np.diff(path,axis=0),axis=1); require((lengths>1e-8).all(),'Repeated sweep point')
    dist=np.r_[0,np.cumsum(lengths)]; tang=np.array([unit(t) for t in np.gradient(path,axis=0)])
    u=np.eye(3)[np.argmin(np.abs(tang[0]))]; frames=[]
    for t in tang:
        u=unit(u-t*(u@t)); frames.append((u.copy(),np.cross(t,u)))
    v=[];n=[];uv=[];f=[]; slope=np.gradient(radii,dist)
    for i,(a,b) in enumerate(frames):
        for j in range(sides+1):
            theta=j*2*np.pi/sides; radial=a*np.cos(theta)+b*np.sin(theta)
            v.append(path[i]+radii[i]*radial);n.append(unit(radial-slope[i]*tang[i]));uv.append([j/sides,dist[i]/tile])
    for i in range(len(path)-1):
        for j in range(sides):
            a=i*(sides+1)+j;b=a+sides+1;f.extend([(a,a+1,b),(a+1,b+1,b)])
    for i,sign in [(0,-1),(-1,1)]:
        a,b=frames[i];start=len(v);v.append(path[i]);n.append(sign*tang[i]);uv.append([.5,.5])
        for j in range(sides):
            theta=j*2*np.pi/sides; v.append(path[i]+radii[i]*(a*np.cos(theta)+b*np.sin(theta)));n.append(sign*tang[i]);uv.append([.5+.5*np.cos(theta),.5+.5*np.sin(theta)])
        for j in range(sides):
            face=(start,start+1+j,start+1+(j+1)%sides);f.append(face if sign>0 else face[::-1])
    return Mesh(np.array(v),np.array(n),np.array(uv),np.array(f)).validate()

def curve(a,b,bend,steps):
    t=np.linspace(0,1,steps)[:,None];return a+(b-a)*t+4*t*(1-t)*bend

def foliage_leaf(a,d,width,length,detail=0):
    """One curved mesh; glTF doubleSided handles backfaces without duplicate geometry."""
    a=np.asarray(a);d=unit(d);side=unit(np.cross(d,[0,1,0]));up=np.cross(side,d)
    if detail==0:
        v=[a];uv=[[.5,0]];f=[[0,1,2],[0,2,3]]
        for t in (.32,.68):
            c=a+d*length*t+up*width*.05;w=width*.5*np.sin(np.pi*t)
            v.extend([c-side*w,c+up*width*.13,c+side*w]);uv.extend([[0,t],[.5,t],[1,t]])
        v.append(a+d*length-up*width*.12);uv.append([.5,1]);f.extend([[1,4,5],[1,5,2],[2,5,6],[2,6,3],[4,7,5],[5,7,6]])
    else:
        c=a+d*length*.46;v=[a,c-side*width*.5,c+up*width*.12,c+side*width*.5,a+d*length-up*width*.1];uv=[[.5,0],[0,.46],[.5,.46],[1,.46],[.5,1]];f=[[0,1,2],[0,2,3],[1,4,2],[2,4,3]]
    return mesh_from_arrays(v,f,uv)

def needle_spray(a,d,width,length,detail=0):
    """Four pointed, divergent needle strips per spray; two in reduced LOD."""
    a=np.asarray(a);d=unit(d);side=unit(np.cross(d,[0,1,0]));up=np.cross(side,d);meshes=[]
    for i,angle in enumerate(np.linspace(-.75,.75,4 if detail==0 else 2)):
        axis=unit(d*np.cos(angle)+side*np.sin(angle)+up*(.16*(-1)**i));s=unit(np.cross(axis,up));base=a+d*length*.045*i;mid=base+axis*length*.46;tip=base+axis*length*(.85+.06*i);w=width*.10
        v=[base,mid-s*w,mid+s*w,tip];uv=[[.5,0],[0,.46],[1,.46],[.5,1]];f=[[0,1,2],[1,3,2]]
        meshes.append(mesh_from_arrays(v,f,uv))
    return combine(meshes)

def tree(ctx,p):
    fields(p,('height','crown','seed','branches','leaves','lod_count','bark','foliage','origin','style'))
    h=number(p.get('height',5),'height',1,30); crown=number(p.get('crown',h*.65),'crown',.4,25)
    count=integer(p.get('branches',16),'branches',6,32); leaves=integer(p.get('leaves',24),'leaves',8,48)
    lod=integer(p.get('lod_count',2),'lod_count',0,2); seed=integer(p.get('seed',0),'seed',0,2**32-1)
    style=p.get('style','broadleaf');require(style in ('broadleaf','conifer'),'Unknown tree style')
    rng=np.random.default_rng(seed); tilt=np.array([rng.uniform(-.06,.06)*h,0,rng.uniform(-.06,.06)*h]); trunk=curve(np.zeros(3),np.array([0,h,0])+tilt,tilt*.35,15)
    r=h*.035; wood=[(trunk,np.linspace(r,r*.12,len(trunk)))]
    # Root flares extend to the ground; overlapping branch solids are deliberate.
    for i in range(5):
        a=2*np.pi*i/5; d=np.array([np.cos(a),0,np.sin(a)]);path=curve(np.array([0,h*.095,0]),d*r*3+np.array([0,r*.12,0]),d*r*.2,5)
        wood.append((path,np.linspace(r*.52,r*.08,5)))
    leafdata=[]
    for i in range(count):
        frac=.27+.61*i/(count-1)+rng.uniform(-.018,.018); theta=i*2.399963+rng.uniform(-.3,.3);d=np.array([np.cos(theta),0,np.sin(theta)]); side=np.array([-d[2],0,d[0]])
        a=np.array([np.interp(frac,np.linspace(0,1,len(trunk)),trunk[:,k]) for k in range(3)])
        reach=crown*.5*(max(.12,1-(frac-.27)/.74)**(.6 if style=='conifer' else .23))*rng.uniform(.8,1.08)
        end=a+d*reach+np.array([0,h*(.12 if style=='broadleaf' else .015),0]); path=curve(a,end,-d*reach*.10+np.array([0,h*(-.035 if style=='conifer' else .035),0]),8)
        br=r*(.48-.23*frac);wood.append((path,np.linspace(br,br*.13,len(path))))
        for j in range(3):
            base=path[3+j];sgn=(-1)**j; tip=base+d*reach*.27+side*reach*.29*sgn+np.array([0,h*.075,0]); twig=curve(base,tip,np.array([0,-h*.012,0]),5);wood.append((twig,np.linspace(br*.46,br*.075,5)))
            for k in range(leaves):
                t=rng.uniform(.25,1.15); center=base+(tip-base)*t; angle=rng.uniform(0,2*np.pi)
                axis=np.array([np.cos(angle),rng.uniform(-.4,.65),np.sin(angle)])
                # Small clustered twigs/leaves, not disconnected canopy spheres.
                center=base+(tip-base)*min(t,1.0)
                length=h*rng.uniform(.042,.077)*(1.12 if style=='conifer' else 1); width=length*(.30 if style=='conifer' else rng.uniform(.48,.78))
                leafdata.append((center,axis,width,length,(i+j+k)%3))
    mats=p.get('foliage',[GREEN,LIGHT,DARK]);require(isinstance(mats,list) and len(mats)==3,'foliage requires 3 material specs')
    levels=[]
    for level in range(lod+1):
        parts=[('wood',combine([curved_tube(path,rs,max(6,12//(level+1)),max(.1,h*.15)) for path,rs in wood]),p.get('bark',BARK),[0,0,0])]
        for group in range(3):
            data=[x for x in leafdata if x[-1]==group][::2**level]; generator=needle_spray if style=='conifer' else foliage_leaf; parts.append((f'foliage_{group}',combine([generator(*x[:4],detail=level) for x in data]),mats[group],[0,0,0]))
        levels.append(parts)
    return publish_parts(ctx,p,levels,extra={'style':style,'seed':seed,'branch_solids':len(wood),'foliage_element_count':len(leafdata),'foliage_kind':'needle_sprays' if style=='conifer' else 'curved_leaves','limitations':['Stylized procedural tree; overlapping wood solids, double-sided zero-thickness leaves; no botanical species claim, wind or runtime. LODs share a pivot but foliage coverage changes.']},double_sided_parts=("foliage_0","foliage_1","foliage_2"))

def fern(ctx,p):
    fields(p,('height','spread','fronds','leaflets','seed','lod_count','foliage','origin'))
    h=number(p.get('height',.65),'height',.15,3); spread=number(p.get('spread',1),'spread',.2,5); f=integer(p.get('fronds',10),'fronds',4,24); n=integer(p.get('leaflets',10),'leaflets',4,20); lod=integer(p.get('lod_count',1),'lod_count',0,2)
    seed=integer(p.get('seed',0),'seed',0,2**32-1); rng=np.random.default_rng(seed); data=[]; stems=[]
    for i in range(f):
        theta=i*2.399963+rng.uniform(-.15,.15); d=np.array([np.cos(theta),0,np.sin(theta)]);s=np.array([-d[2],0,d[0]]); length=spread*.5*rng.uniform(.65,1.1); high=h*rng.uniform(.65,1)
        def pos(t):return d*length*t+np.array([0,high*(1.9*t-1.25*t*t),0])
        path=np.array([pos(t) for t in np.linspace(0,1,13)]);stems.append((path,np.linspace(h*.014,h*.002,13)))
        for j,t in enumerate(np.linspace(.16,.95,n)):
            l=length*.36*np.sin(np.pi*t)**.75
            for sign in (-1,1):data.append((pos(t),d*.48+s*sign+np.array([0,.12,0]),l*.34,l))
    levels=[]
    for i in range(lod+1):
        levels.append([('stems',combine([curved_tube(a,b,max(5,9//(i+1)),h) for a,b in stems]),DARK,[0,0,0]),('leaflets',combine([foliage_leaf(*x,detail=i) for j in range(0,len(data),2*(2**i)) for x in data[j:j+2]]),p.get('foliage',GREEN),[0,0,0])])
    return publish_parts(ctx,p,levels,extra={'style':'fern','seed':seed,'limitations':['Stylized geometric fronds; no species certification or wind.']},double_sided_parts=("leaflets",))

def fungus(ctx,p):
    fields(p,('height','diameter','style','segments','lod_count','cap','stem','gills','origin'))
    h=number(p.get('height',.22),'height',.05,2);d=number(p.get('diameter',.23),'diameter',.05,2);s=integer(p.get('segments',48),'segments',16,128);lod=integer(p.get('lod_count',1),'lod_count',0,2);style=p.get('style','parasol');require(style in ('parasol','bolete'),'Unknown fungus style')
    r=d/2; top=h*.70;cap=p.get('cap',{'name':'cap','color':[.46,.17,.085,1],'roughness':.82});st=p.get('stem',{'name':'stem','color':[.69,.55,.36,1],'roughness':.85});gi=p.get('gills',{'name':'gills','color':[.35,.20,.12,1],'roughness':.9})
    levels=[]
    for i in range(lod+1):
        n=max(8,s//2**i); stalk=lathe([(0,0),(r*.17,0),(r*.20,h*.07),(r*.11,h*.4),(r*.13,top),(0,top)],n)
        underside=lathe([(0,top),(r*.36,top-h*.025),(r*.8,top-h*.035),(r,top),(0,top+h*.01)],n)
        profile=[(0,top),(r,top),(r*.98,top+h*.045),(r*.80,top+h*(.12 if style=='parasol' else .19)),(r*.45,top+h*.27),(r*.15,h*.995),(0,h)]
        parts=[('stalk',stalk,st,[0,0,0]),('cap',lathe(profile,n),cap,[0,0,0]),('underside',underside,gi,[0,0,0])]
        if style=='parasol':
            from .geometry import box, rotation_xyz
            ribs=[]
            for j in range(n):
                angle=j*360/n; rib=box([r*.64,max(.001,h*.018),max(.001,r*.012)]).moved([r*.48,top-h*.04,0]).rotated(rotation_xyz([0,angle,0]));ribs.append(rib)
            parts.append(('gill_ribs',combine(ribs),gi,[0,0,0]))
        levels.append(parts)
    return publish_parts(ctx,p,levels,extra={'style':style,'limitations':['Stylized fungus prop, not an identification guide. Components are overlapping solids.']})

RECIPES=[Recipe('model.tree','Curved branching broadleaf/conifer-inspired tree with clustered leaf geometry and static LODs.',{'height':'m','crown':'nominal width m','seed':'uint32','branches':'6..32','leaves':'8..48 per twig','lod_count':'0..2','bark':'material','foliage':'three material specs','origin':'ground/center/authored','style':'broadleaf/conifer'},tree),Recipe('model.fern','Arching fronds with paired geometric leaflets.',{'height':'m','spread':'m','fronds':'4..24','leaflets':'4..20 pairs','seed':'uint32','lod_count':'0..2','foliage':'material','origin':'ground/center/authored'},fern),Recipe('model.fungus','Layered stylized mushroom with modeled stalk, cap and optional gills.',{'height':'m','diameter':'m','style':'parasol/bolete','segments':'16..128','lod_count':'0..2','cap':'material','stem':'material','gills':'material','origin':'ground/center/authored'},fungus)]
