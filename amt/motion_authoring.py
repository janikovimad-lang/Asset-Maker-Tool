"""Offline clip layering and animated-parent two-bone IK baking."""
import numpy as np
from scipy.spatial.transform import Rotation
from .common import Recipe,fields,require,number,integer,vec,json_write,ident
from .rigging import source,editor
from .glb import read
from .animation_tools import names,clip,tracks,sample,rotation,append,output
from .animation_review import world
from .animation_ik import solve
from .motion_quality import review_motion


def grid(duration,fps,extra=()):
    n=int(np.ceil(duration*fps))+1;require(n<=10000,'Motion sample budget exceeded');ts=np.unique(np.asarray(np.r_[np.linspace(0,duration,n),extra],dtype=np.float32)).astype(float);require(len(ts)<=10000,'Motion sample budget exceeded');return ts


def rest(d,n,path):
    return np.asarray(d['nodes'][n].get(path,{'rotation':[0,0,0,1],'translation':[0,0,0],'scale':[1,1,1]}[path]),float)


def blend(current,target,base,weight,path,mode):
    w=weight[:,None]
    if path=='rotation':
        c=rotation(current);t=rotation(target);r=rotation(base)
        delta=(c.inv()*t) if mode=='override' else (r.inv()*t)
        return (c*Rotation.from_rotvec(delta.as_rotvec()*w)).as_quat()
    if mode=='override':return current+(target-current)*w
    if path=='translation':return current+(target-base)*w
    require((base>0).all() and (target>0).all() and (current>0).all(),'Additive scale requires positive values');return current*(target/base)**w


def finish(ctx,w,prov,p,extra):
    name=p['name'];samples=integer(p.get('review_samples',61),'review_samples',2,121);strict=p.get('strict',False);require(type(strict) is bool,'strict must be boolean');checks=p.get('checks',[]);nodes=p.get('review_nodes',[])
    meta=output(ctx,w,prov,extra);report=review_motion(ctx.output/'model.glb',name,checks,samples,nodes);require(not strict or report['passed'],'Motion contract failed: '+str([x for x in report['checks'] if not x['passed']]))
    json_write(ctx.output/'motion_report.json',report);meta.update(report='motion_report.json',motion_contract={'clip':name,'checks':checks,'nodes':nodes,'samples':samples,'strict':strict});return meta


def compose(ctx,p):
    fields(p,('source','asset','license','credit','name','duration','fps','layers','checks','review_nodes','review_samples','strict'),('name','duration','layers'))
    src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);duration=number(p['duration'],'duration',.01,600);fps=integer(p.get('fps',30),'fps',1,120);layers=p['layers'];require(isinstance(layers,list) and 1<=len(layers)<=16,'1..16 layers required');lookup=names(d);extra=[];prepared=[];keys=set()
    for layer in layers:
        fields(layer,('clip','mode','start','end','source_start','source_end','weight','envelope','nodes'),('clip',));tr=list(tracks(d,b,clip(d,layer['clip'])));require(tr and all(x[-1]=='LINEAR' for x in tr),'Layer composition requires LINEAR TRS; STEP/CUBICSPLINE unsupported')
        span=float(max(t[-1] for _,_,t,_,_ in tr));require(span>0,'Positive source clip duration required');start=number(layer.get('start',0),'start',0,duration);end=number(layer.get('end',duration),'end',start,duration);ss=number(layer.get('source_start',0),'source_start',0,span);se=number(layer.get('source_end',span),'source_end',ss,span);require(end>start and se>ss,'Nonempty source and destination intervals required')
        mode=layer.get('mode','override');require(mode in ('override','additive'),'Unknown layer mode');weight=number(layer.get('weight',1),'weight',0,1);env=layer.get('envelope',[[0,1],[1,1]]);require(isinstance(env,list) and 2<=len(env)<=64,'2..64 envelope points');env=np.array([vec(x,2,'envelope',0,1) for x in env]);require(env[0,0]==0 and env[-1,0]==1 and (np.diff(env[:,0])>0).all(),'Envelope times strictly increase from 0 to 1')
        if 'nodes' in layer:
            mask=layer['nodes'];require(isinstance(mask,list) and mask and all(n in lookup for n in mask),'Unknown/ambiguous layer mask nodes');ids={lookup[n] for n in mask};tr=[x for x in tr if x[0] in ids];require(tr,'Layer mask selects no tracks')
        for n,path,t,v,m in tr:
            keys.add((n,path));extra.extend((start+(t[(t>=ss)&(t<=se)]-ss)/(se-ss)*(end-start)).tolist())
        extra.extend((start+env[:,0]*(end-start)).tolist());prepared.append((tr,start,end,ss,se,mode,weight,env))
    ts=grid(duration,fps,extra);require(len(ts)*len(keys)<=500000,'Layer channel sample budget exceeded');values={(n,path):np.repeat(rest(d,n,path)[None,:],len(ts),axis=0) for n,path in sorted(keys)}
    for tr,start,end,ss,se,mode,weight,env in prepared:
        u=np.clip((ts-start)/(end-start),0,1);active=(ts>=np.float32(start))&(ts<=np.float32(end));weights=np.interp(u,env[:,0],env[:,1])*weight*active
        for n,path,t,v,m in tr:values[n,path]=blend(values[n,path],sample(t,v,m,path,ss+u*(se-ss)),rest(d,n,path),weights,path,mode)
    append(w,p['name'],[(n,path,ts,v,'LINEAR') for (n,path),v in values.items()]);return finish(ctx,w,prov,p,{'motion_authoring':{'operation':'compose','layers':len(layers),'baked_keys_per_track':len(ts)},'limitations':['Ordered local override or rest-relative additive layers; linear output at sampled keys, no automatic transition smoothing. Use zero envelope at interior boundaries for smooth fades. No STEP/cubic/morph tracks.']})


def constrain(ctx,p):
    fields(p,('source','asset','license','credit','name','clip','chain','times','targets','pole','fps','checks','review_nodes','review_samples','strict'),('name','clip','chain','times','targets','pole'))
    src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);lookup=names(d);chain=p['chain'];require(isinstance(chain,list) and len(chain)==3 and len(set(chain))==3 and all(x in lookup for x in chain),'Three distinct named joints required');a,j,c=[lookup[x] for x in chain];require(j in d['nodes'][a].get('children',[]) and c in d['nodes'][j].get('children',[]),'Direct chain required');parent=next((i for i,n in enumerate(d['nodes']) if a in n.get('children',[])),None)
    tr=list(tracks(d,b,clip(d,p['clip'])));require(tr and all(t[-1]=='LINEAR' for t in tr),'Animated IK requires LINEAR TRS');duration=float(max(t[-1] for _,_,t,_,_ in tr));require(duration>0,'Positive source duration required');times=np.asarray([number(t,'time',0,duration+1e-6) for t in p['times']]);targets=np.array([vec(t,3,'target',-1000,1000) for t in p['targets']]);require(2<=len(times)<=10000 and len(targets)==len(times) and times[0]==0 and abs(times[-1]-duration)<1e-6 and (np.diff(times)>0).all(),'Target keys must span clip duration');pole=np.array(vec(p['pole'],3,'world pole',-1000,1000));fps=integer(p.get('fps',30),'fps',1,120);ts=grid(duration,fps,np.r_[times,*[t for _,_,t,_,_ in tr]]);require(len(ts)*(len(tr)+2+len(d['nodes']))<=500000,'IK sample budget exceeded');values={(n,path):sample(t,v,m,path,ts) for n,path,t,v,m in tr};qa=[];qj=[];errors=[]
    for k,t in enumerate(ts):
        o={}
        for (n,path),v in values.items():o.setdefault(n,{})[path]=v[k]
        mat=world(d,o);require(all(i in mat and 'matrix' not in d['nodes'][i] for i in (a,j,c)),'Active TRS chain required');basis=[mat[i][:3,:3] for i in (a,j,c)]+([mat[parent][:3,:3]] if parent is not None else [np.eye(3)])
        require(all(np.allclose(x.T@x,np.eye(3),atol=2e-6) and np.linalg.det(x)>0 for x in basis),'IK requires rigid world bases (no scaled/reflected ancestors)');target=np.array([np.interp(t,times,targets[:,i]) for i in range(3)]);r1,r2,_=solve(*(mat[i][:3,3] for i in (a,j,c)),target,pole);aw=r1*Rotation.from_matrix(basis[0]);jw=r1*r2*Rotation.from_matrix(basis[1]);local_a=(Rotation.from_matrix(basis[3]).inv()*aw).as_quat();local_j=(aw.inv()*jw).as_quat();qa.append(local_a);qj.append(local_j);o.setdefault(a,{})['rotation']=local_a;o.setdefault(j,{})['rotation']=local_j;errors.append(float(np.linalg.norm(world(d,o)[c][:3,3]-target)))
    require(max(errors)<1e-5,'IK solve error at baked samples');values[a,'rotation']=np.array(qa);values[j,'rotation']=np.array(qj);append(w,p['name'],[(n,path,ts,v,'LINEAR') for (n,path),v in sorted(values.items())]);return finish(ctx,w,prov,p,{'motion_authoring':{'operation':'constrain','source_clip':p['clip'],'chain':chain,'baked_keys':len(ts),'max_solver_error_m':max(errors)},'limitations':['Two-bone IK baked over a moving base clip; fixed world pole, nonsingular reachable targets, rigid ancestors only. No joint angle limits, obstacle avoidance, contact physics or guaranteed between-key accuracy.']})

COMMON={'source':'local GLB','asset':'model dependency','license':'required for external source','credit':'optional attribution','name':'new clip name','fps':'bake sample rate, 1..120','checks':'sampled motion limits','review_nodes':'trajectory node names','review_samples':'2..121 uniform samples plus authored keys for trajectories','strict':'reject failed motion checks'}
RECIPES=[Recipe('animation.compose','Bake ordered override and additive local animation layers.',{**COMMON,'duration':'output duration seconds','layers':'source clip, time mapping, weight envelope and node mask'},compose),Recipe('animation.constrain','Bake two-bone IK over an existing animated base clip.',{**COMMON,'clip':'base clip selector','chain':'three direct joint names','times':'world target times spanning base clip','targets':'world XYZ metres','pole':'fixed world XYZ pole'},constrain)]
