"""Analytic offline two-bone IK with explicit pole, baked as local rotation keys."""
import numpy as np
from scipy.spatial.transform import Rotation
from .common import Recipe,fields,require,vec,number
from .rigging import source,editor
from .glb import read
from .animation_tools import names,append,output
from .animation_review import world


def solve(a,b,c,target,pole):
    a,b,c,target,pole=map(lambda x:np.asarray(x,float),(a,b,c,target,pole));l1=np.linalg.norm(b-a);l2=np.linalg.norm(c-b);delta=target-a;distance=np.linalg.norm(delta);require(l1>1e-8 and l2>1e-8 and distance>1e-8,'Degenerate IK chain/target');require(abs(l1-l2)+1e-7<distance<l1+l2-1e-7,'Target outside nonsingular reach');direction=delta/distance;side=pole-a;side-=direction*(side@direction);require(np.linalg.norm(side)>1e-8,'Pole collinear with target');side/=np.linalg.norm(side);proj=(l1*l1-l2*l2+distance*distance)/(2*distance);elbow=a+direction*proj+side*np.sqrt(max(0,l1*l1-proj*proj));r1=Rotation.align_vectors([(elbow-a)/l1],[(b-a)/l1])[0];r2=Rotation.align_vectors([(target-elbow)/l2],[r1.apply(c-b)/l2])[0];return r1,r1.inv()*r2*r1,elbow


def ik(ctx,p):
    fields(p,('source','asset','license','credit','name','chain','times','targets','pole'),('name','chain','times','targets','pole'));src,prov=source(ctx,p);d,b=read(src);w=editor(d,b);lookup=names(d);require(len(p['chain'])==3 and len(set(p['chain']))==3 and set(p['chain'])<=set(lookup),'Three distinct named joints required');ids=[lookup[x] for x in p['chain']];a,j,c=ids;require(j in d['nodes'][a].get('children',[]) and c in d['nodes'][j].get('children',[]),'Direct chain required');mat=world(d)
    # The world rest bases of the chain must be identity, so local and global axes agree.
    require(all(np.allclose(mat[i][:3,:3],np.eye(3),atol=1e-6) and 'matrix' not in d['nodes'][i] for i in ids),'IK requires translation-only rest chain and ancestors');ts=np.array([number(x,'time',0,600) for x in p['times']]);require(2<=len(ts)<=10000 and len(ts)==len(p['targets']),'Invalid IK key count');pole=vec(p['pole'],3,'pole');v1=[];v2=[]
    for t in p['targets']:
        r1,r2,_=solve(*(mat[i][:3,3] for i in ids),vec(t,3,'target'),pole);v1.append(r1.as_quat());v2.append(r2.as_quat())
    append(w,p['name'],[(a,'rotation',ts,np.array(v1),'LINEAR'),(j,'rotation',ts,np.array(v2),'LINEAR')]);return output(ctx,w,prov,{'limitations':['Two-bone IK targets exact at authored keys; between keys quaternion interpolation, no constraints or collision.']})
RECIPES=[Recipe('animation.ik','Bake analytic two-bone IK to local rotation keyframes.',{'source/asset':'GLB','name':'new clip','chain':'three direct joint names','times':'seconds','targets':'world XYZ metres','pole':'world XYZ metres'},ik)]
