"""Sampled trajectory/contact contracts and diagnostic plots; no runtime or artistic scoring."""
import numpy as np
from PIL import Image,ImageDraw
from .common import fields, require, number, integer, vec
from .glb import read
from .animation_tools import names,clip,tracks
from .animation_review import poses,inspect_animation,deformed


def _mesh_probe(spec, lookup, doc, duration):
    kind=spec['kind']
    key='plane' if kind=='plane_penetration' else 'target'
    fields(spec,('kind','node','start','end','maximum',key),('kind','node','maximum',key))
    node=lookup.get(spec['node'])
    require(node is not None and 'mesh' in doc['nodes'][node],'Surface motion probe requires a mesh node')
    start=number(spec.get('start',0),'start',0,duration)
    end=number(spec.get('end',duration),'end',start,duration)
    require(end>start,'Nonempty surface probe interval required')
    if kind=='plane_penetration':
        plane=spec[key]
        fields(plane,('normal','offset_m'),('normal','offset_m'))
        axis=np.array(vec(plane['normal'],3,'plane normal',-1,1))
        require(np.linalg.norm(axis)>1e-8,'Plane normal must be nonzero')
        data=(axis/np.linalg.norm(axis),number(plane['offset_m'],'plane offset_m',-10000,10000))
    else:
        data=np.asarray(vec_target(spec))
    return spec,node,start,end,data,number(spec['maximum'],'maximum',0,1e12)


def _surface_measurements(d,b,selector,probes,samples):
    estimates=[]
    work=0
    for spec,i,start,end,data,maximum in probes:
        mesh=d['meshes'][d['nodes'][i]['mesh']]
        work+=samples*sum(d['accessors'][p['attributes']['POSITION']]['count'] for p in mesh['primitives'])
        require(work<=20_000_000,'Surface motion probe budget exceeded')
        require(not any(p.get('targets') for p in mesh['primitives']),'Surface probes require no morph targets')
        measured=0.
        for pose in poses(d,b,selector,np.linspace(start,end,samples)):
            points=[x for _,_,x in deformed(d,b,pose,only_nodes={i})]
            require(points,'Surface probe node outside active scene')
            if spec['kind']=='plane_penetration':
                axis,level=data
                error=max(0.,max(level-float((x@axis).min()) for x in points))
            else:
                error=min(float(np.linalg.norm(x-data,axis=1).min()) for x in points)
            measured=max(measured,error)
        estimates.append({'kind':spec['kind'],'node':spec['node'],'start_s':start,'end_s':end,
                          'target':spec.get('target'),'plane':spec.get('plane'),'maximum':maximum,
                          'measured':measured,'passed':measured<=maximum+1e-8,'samples':samples})
    return estimates


def review_motion(path, selector, checks=(), samples=61, nodes=()):
    d,b=read(path);a=clip(d,selector);tr=list(tracks(d,b,a));require(tr,'Empty clip');duration=float(max(t[-1] for _,_,t,_,_ in tr));require(duration>0,'Positive motion duration required');samples=integer(samples,'samples',2,121)
    lookup=names(d);require(isinstance(checks,(list,tuple)) and len(checks)<=32,'At most 32 motion checks');require(isinstance(nodes,(list,tuple)) and len(nodes)<=32,'At most 32 trajectory nodes');selected=list(dict.fromkeys(nodes));boundaries=[0.,duration];parsed=[];probes=[]
    for check in checks:
        if isinstance(check,dict) and check.get('kind') in ('plane_penetration','vertex_contact'):
            probes.append(_mesh_probe(check,lookup,d,duration))
            continue
        fields(check,('kind','node','start','end','target','maximum'),('kind','maximum'));kind=check['kind'];require(kind in ('contact','speed','acceleration','loop','collapsed_triangles','area_ratio'),'Unknown motion check');maximum=number(check['maximum'],'maximum',0,1e12)
        if kind in ('contact','speed','acceleration','loop'):
            require(check.get('node') in lookup,'Unknown/ambiguous trajectory node');selected.append(check['node']);start=min(duration,number(check.get('start',0),'start',0,duration+1e-6));end=min(duration,number(check.get('end',duration),'end',start,duration+1e-6));require(end>start,'Nonempty motion interval required');boundaries.extend([start,end]);target=vec_target(check) if kind=='contact' else None;require(kind=='contact' or 'target' not in check,'Target only for contact');parsed.append((kind,check['node'],start,end,target,maximum))
        else:
            require(not set(check)&{'node','start','end','target'},'Deformation check applies to whole clip');parsed.append((kind,None,0,duration,None,maximum))
    selected=list(dict.fromkeys(selected));require(len(selected)<=32 and all(n in lookup for n in selected),'Unknown/ambiguous trajectory nodes or limit exceeded')
    # Include explicitly authored keys and interval boundaries where affordable; never silently drop keys.
    ts=np.unique(np.r_[np.linspace(0,duration,samples),boundaries,*[t for _,_,t,_,_ in tr]].astype(np.float32)).astype(float)
    require(len(ts)<=10000 and len(ts)*len(d['nodes'])<=500000,'Trajectory sampling budget exceeded')
    trajectories={n:[] for n in selected}
    for pose in poses(d,b,selector,ts):
        for n in selected:require(lookup[n] in pose,'Trajectory node outside active scene');trajectories[n].append(pose[lookup[n]][:3,3])
    trajectories={n:np.asarray(x) for n,x in trajectories.items()};results=[];deform=None
    for kind,n,start,end,target,maximum in parsed:
        if n is not None:
            mask=(ts>=np.float32(start))&(ts<=np.float32(end));p=trajectories[n][mask];t=ts[mask];require(len(t)>=2,'Motion interval collapsed at float32 precision')
            if kind=='contact':value=float(np.linalg.norm(p-target,axis=1).max())
            elif kind=='speed':value=float((np.linalg.norm(np.diff(p,axis=0),axis=1)/np.diff(t)).max())
            elif kind=='acceleration':
                require(samples>=3,'Acceleration requires at least three samples');at=np.linspace(start,end,samples);points=np.array([pose[lookup[n]][:3,3] for pose in poses(d,b,selector,at)]);value=float(np.linalg.norm(np.diff(points,n=2,axis=0),axis=1).max()/((end-start)/(samples-1))**2)
            else:value=float(np.linalg.norm(p[-1]-p[0]))
        else:
            if deform is None:
                require(all(p.get('mode',4)==4 and not p.get('targets') for m in d.get('meshes',[]) for p in m['primitives']),'Deformation contracts require triangle lists without morph targets')
                deform=inspect_animation(path,selector,samples)['clips'][0]
            value=deform['collapsed_triangle_samples' if kind=='collapsed_triangles' else 'max_triangle_area_ratio']
        results.append({'kind':kind,'node':n,'start_s':start,'end_s':end,'target':target,'maximum':maximum,'measured':value,'passed':bool(value<=maximum+1e-8)})
    results.extend(_surface_measurements(d,b,selector,probes,samples))
    return {'clip':selector,'duration_s':duration,'samples_requested':samples,'trajectory_samples':len(ts),'times_s':ts.tolist(),'trajectories':{n:{'positions_m':x.tolist(),'path_length_m':float(np.linalg.norm(np.diff(x,axis=0),axis=1).sum()),'max_sample_speed_m_s':float((np.linalg.norm(np.diff(x,axis=0),axis=1)/np.diff(ts)).max())} for n,x in trajectories.items()},'checks':results,'passed':all(x['passed'] for x in results),'deformation':deform,'limitations':['Node tracks measure origins. Surface probes sample deformed vertices and do not test continuous mesh collision. Speed and acceleration are sampled finite differences, not continuous peaks. Acceleration uses uniform interval samples. Deformation checks use uniform samples and require triangle lists without morph targets. No artistic approval.']}


def vec_target(check):
    from .common import vec
    require('target' in check,'Contact requires fixed world target');return vec(check['target'],3,'target',-10000,10000)


def trajectory_preview(report,out):
    data=report['trajectories'];require(data,'No trajectory nodes requested');im=Image.new('RGB',(960,440),(24,30,39));draw=ImageDraw.Draw(im);draw.text((18,10),'World joint trajectories (sampled) | X-Y and X-Z',fill='white');palette=['#60a5fa','#fbbf24','#6ee7b7','#f472b6','#c4b5fd','#fca5a5'];allp=np.concatenate([np.array(x['positions_m']) for x in data.values()]);targets=[x['target'] for x in report['checks'] if x['target'] is not None]
    if targets:allp=np.vstack([allp,targets])
    lo=allp.min(0);hi=allp.max(0)
    for panel,axes in enumerate(((0,1),(0,2))):
        offset=20+panel*470;scale=350/max(float((hi-lo)[list(axes)].max()),1e-6);center=(lo+hi)/2
        def xy(p):return (offset+225+(p[axes[0]]-center[axes[0]])*scale,220-(p[axes[1]]-center[axes[1]])*scale)
        draw.rectangle((offset,35,offset+450,405),outline='#435063');draw.text((offset+5,40),'XY' if panel==0 else 'XZ',fill='white')
        for i,(name,record) in enumerate(data.items()):
            color=palette[i%len(palette)];pts=[xy(p) for p in record['positions_m']];draw.line(pts,fill=color,width=3);x,y=pts[0];draw.ellipse((x-4,y-4,x+4,y+4),outline='white');x,y=pts[-1];draw.rectangle((x-3,y-3,x+3,y+3),outline=color)
        for target in targets:
            x,y=xy(target);draw.line((x-6,y,x+6,y),fill='white');draw.line((x,y-6,x,y+6),fill='white')
    draw.text((20,418),'White circle = start; square = end; cross = requested contact target',fill='white');im.save(out)


def motion_preview(path,selector,out,nodes=(),samples=32):
    """Fixed-frame orthographic GIF of actual sampled deformation; no materials or runtime."""
    from .geometry_review import load_model,triangles,frame,VIEWS
    from .common import require
    d,b,base=load_model(path);tr=list(tracks(d,b,clip(d,selector)));require(tr,'Empty clip');duration=float(max(t[-1] for _,_,t,_,_ in tr));require(duration>0,'Positive motion duration required');count=integer(samples,'preview samples',2,48);require(len(base)*count<=1_000_000,'Motion preview triangle budget exceeded')
    lookup=names(d);require(len(nodes)<=32 and all(n in lookup for n in nodes),'Unknown trajectory nodes');times=np.linspace(0,duration,count);states=[];lo=base.min(axis=(0,1));hi=base.max(axis=(0,1))
    for pose in poses(d,b,selector,times):
        tri=triangles(d,b,pose);points={n:pose[lookup[n]][:3,3] for n in nodes};lo=np.minimum(lo,tri.min(axis=(0,1)));hi=np.maximum(hi,tri.max(axis=(0,1)));states.append((tri,points))
        if points:lo=np.minimum(lo,np.min(list(points.values()),axis=0));hi=np.maximum(hi,np.max(list(points.values()),axis=0))
    center=(lo+hi)/2;span=max(float((hi-lo).max()),1e-8);size=256;images=[];palette=['#60a5fa','#fbbf24','#6ee7b7','#f472b6','#c4b5fd','#fca5a5']
    for t,(tri,points) in zip(times,states):
        im=Image.new('RGB',(size*2,size+42),'#101820');draw=ImageDraw.Draw(im);draw.text((8,5),f'{selector} | {t:.3f}s / {duration:.3f}s | sampled wireframe',fill='white')
        for k,view in enumerate(VIEWS[:2]):
            _,wire=frame(tri,view,center,span,size);im.paste(wire,(k*size,20));draw.text((k*size+6,size+25),view[3],fill='white');a,b_,_,_=view
            for i,(name,p) in enumerate(points.items()):
                x=k*size+size/2+(p[a]-center[a])*(size*.88/span);y=20+size/2-(p[b_]-center[b_])*(size*.88/span);color=palette[i%len(palette)];draw.ellipse((x-3,y-3,x+3,y+3),fill=color);draw.text((x+4,y-8),name,fill=color)
        images.append(im)
    delay=max(20,round(duration*1000/(count-1)/10)*10);images[0].save(out,save_all=True,append_images=images[1:],duration=delay,loop=0,disposal=2,optimize=False);return {'samples':count,'duration_s':duration,'frame_delay_ms':delay,'limitations':['GIF diagnostic playback, sampled wireframe only, duration rounded to GIF timing. Not engine playback or PBR render.']}
