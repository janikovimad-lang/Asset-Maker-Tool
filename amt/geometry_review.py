"""Deterministic orthographic geometry review; not a PBR renderer or a quality score."""
import numpy as np
from PIL import Image, ImageDraw
from .common import require
from .glb import read, inspect
from .character_assets import accessor
from .animation_review import world, deformed, poses
from .animation_tools import tracks

VIEWS = ((0,1,2,'Front XY'), (2,1,0,'Side ZY'), (0,2,1,'Top XZ'))
LIMIT = 150_000


def triangles(doc, blob, matrices):
    groups = []
    count = 0
    for _, p, x in deformed(doc, blob, matrices):
        mode = p.get('mode',4)
        require(mode in (4,5,6), 'Geometry preview supports triangle primitives only')
        ids = accessor(doc,blob,p['indices']).ravel() if 'indices' in p else np.arange(len(x))
        if mode == 4: f = ids.reshape(-1,3)
        elif mode == 5: f = np.stack((ids[:-2],ids[1:-1],ids[2:]),axis=1)
        else: f = np.stack((np.full(len(ids)-2,ids[0]),ids[1:-1],ids[2:]),axis=1)
        count += len(f); require(count <= LIMIT, f'Preview limited to {LIMIT} scene triangles')
        if len(f): groups.append(x[f])
    require(groups,'No triangle geometry')
    return np.concatenate(groups)


def load_model(path):
    m = inspect(path); require(m['scene_triangles'] <= LIMIT,'Geometry preview triangle limit exceeded')
    doc, blob = read(path)
    require(not doc.get('extensionsRequired'),'Required glTF extensions not supported by geometry preview')
    require(not any(p.get('targets') for mesh in doc.get('meshes',[]) for p in mesh['primitives']), 'Morph geometry preview unsupported')
    return doc,blob,triangles(doc,blob,world(doc))


def frame(tris, view, center, span, size=256):
    a,b,c,_=view; t=(tris[:,:,[a,b]]-center[[a,b]])*(size*.88/span)
    t[:,:,0]+=size/2; t[:,:,1]=size/2-t[:,:,1]
    coords=np.rint(t).astype(int); mask=Image.new('1',(size,size)); wire=Image.new('RGB',(size,size),'#17212b'); md=ImageDraw.Draw(mask); wd=ImageDraw.Draw(wire)
    for poly in coords:
        xy=[tuple(v) for v in poly]; md.polygon(xy,fill=1); wd.line(xy+[xy[0]],fill='#83b2c7',width=1)
    return mask,wire


def contact_sheet(before, after, out, size=256):
    """Both sides use one world-space orthographic framing; IoU is sampled raster coverage."""
    points=np.concatenate([before.reshape(-1,3),after.reshape(-1,3)]); center=(points.min(0)+points.max(0))/2; span=max(float(np.ptp(points,axis=0).max()),1e-8)
    sheet=Image.new('RGB',(size*4,(size+28)*3+26),'#101820'); draw=ImageDraw.Draw(sheet)
    for i, name in enumerate(('Before silhouette','After silhouette','Before wireframe','After wireframe')): draw.text((i*size+8,7),name,fill='white')
    results=[]
    for i, view in enumerate(VIEWS):
        ma,wa=frame(before,view,center,span,size); mb,wb=frame(after,view,center,span,size)
        aa=np.asarray(ma); bb=np.asarray(mb); union=int((aa|bb).sum()); inter=int((aa&bb).sum()); iou=inter/union if union else None
        y=26+i*(size+28)
        for j,im in enumerate((ma,mb)):
            image=Image.new('RGB',im.size,'#17212b'); image.paste('#b8cad5',(0,0,size,size),im); sheet.paste(image,(j*size,y))
        sheet.paste(wa,(2*size,y));sheet.paste(wb,(3*size,y)); draw.text((8,y+size+5),f'{view[3]} | sampled silhouette IoU: {iou:.4f}' if iou is not None else f'{view[3]} | empty',fill='white')
        results.append({'view':view[3],'iou':iou,'union_pixels':union,'intersection_pixels':inter})
    sheet.save(out);return {'views':results,'resolution':size,'world_span_m':span,'limitations':['Triangle coverage only; ignores transparency, textures, materials, normals, lighting and occlusion appearance. Not a continuous or perceptual error bound.']}


def pose_sheet(path,out):
    d,b,rest=load_model(path); clips=d.get('animations',[]);require(clips,'No clips'); require(len(clips)<=24,'Pose sheet limited to 24 clips')
    rows=[]; all_tris=[rest]
    for i,clip in enumerate(clips):
        tr=list(tracks(d,b,clip));require(tr,'Empty clip');duration=max(float(t[-1]) for _,_,t,_,_ in tr); times=np.linspace(0,duration,3)
        ts=[triangles(d,b,m) for m in poses(d,b,f'#{i}',times)];rows.append((i,clip.get('name',''),times,ts));all_tris+=ts
    lo=np.min([t.min(axis=(0,1)) for t in all_tris],axis=0);hi=np.max([t.max(axis=(0,1)) for t in all_tris],axis=0); center=(lo+hi)/2;span=max(float((hi-lo).max()),1e-8);size=200
    sheet=Image.new('RGB',(3*size,len(rows)*(size+36)),'#101820');draw=ImageDraw.Draw(sheet)
    for k,(i,name,times,ts) in enumerate(rows):
        y=k*(size+36);draw.text((8,y+4),f'#{i} {name}',fill='white')
        for j,(t,tri) in enumerate(zip(times,ts)):
            _,wire=frame(tri,VIEWS[0],center,span,size);sheet.paste(wire,(j*size,y+20));draw.text((j*size+6,y+size+22),f'{t:.3f}s',fill='white')
    sheet.save(out)
    return {'clips':len(rows),'poses_per_clip':3,'world_span_m':span,'limitations':['Front wireframe, sampled positions only; no continuous contact or collision checks.']}


def compare_animation(before,after,out):
    """Compare matching clips at 3 normalized phases with identical projection/framing."""
    da,ba,ra=load_model(before);db,bb,rb=load_model(after)
    ca=da.get('animations',[]);cb=db.get('animations',[])
    require(len(ca)==len(cb) and ca and len(ca)<=12,'Matching clip counts (1..12) required for pose comparison')
    require([a.get('name','') for a in ca]==[a.get('name','') for a in cb],'Clip names or order differ; explicit retargeting correspondence not inferred')
    rows=[]; lo=np.minimum(ra.min(axis=(0,1)),rb.min(axis=(0,1)));hi=np.maximum(ra.max(axis=(0,1)),rb.max(axis=(0,1)))
    require((len(ra)+len(rb))*len(ca)*3<=2_000_000,'Combined pose review triangle budget exceeded')
    for i,(a,b) in enumerate(zip(ca,cb)):
        ta=list(tracks(da,ba,a));tb=list(tracks(db,bb,b));require(ta and tb,'Empty animation')
        dura=max(float(t[-1]) for _,_,t,_,_ in ta);durb=max(float(t[-1]) for _,_,t,_,_ in tb)
        xa=[triangles(da,ba,m) for m in poses(da,ba,f'#{i}',np.linspace(0,dura,3))];xb=[triangles(db,bb,m) for m in poses(db,bb,f'#{i}',np.linspace(0,durb,3))]
        for q in xa+xb:lo=np.minimum(lo,q.min(axis=(0,1)));hi=np.maximum(hi,q.max(axis=(0,1)))
        rows.append((i,a.get('name',''),dura,durb,xa,xb))
    center=(lo+hi)/2;span=max(float((hi-lo).max()),1e-8);size=160;sheet=Image.new('RGB',(size*6,len(rows)*(size+42)+22),'#101820');draw=ImageDraw.Draw(sheet)
    draw.text((8,5),'Before: 0 / 50 / 100%       |       After: 0 / 50 / 100%',fill='white');results=[]
    for n,(i,name,dura,durb,xa,xb) in enumerate(rows):
        y=22+n*(size+42);draw.text((8,y+3),f'#{i} {name} | {dura:.3f}s -> {durb:.3f}s',fill='white');measure=[]
        for j,(a,b) in enumerate(zip(xa,xb)):
            ma,wa=frame(a,VIEWS[0],center,span,size);mb,wb=frame(b,VIEWS[0],center,span,size);aa=np.asarray(ma);bb2=np.asarray(mb);union=int((aa|bb2).sum());iou=int((aa&bb2).sum())/union if union else None
            sheet.paste(wa,(j*size,y+20));sheet.paste(wb,((j+3)*size,y+20));draw.text((j*size+4,y+size+24),f'IoU {iou:.4f}' if iou is not None else 'empty',fill='white');measure.append({'phase':j/2,'silhouette_iou':iou})
        results.append({'index':i,'name':name,'before_duration_s':dura,'after_duration_s':durb,'phases':measure})
    sheet.save(out);return {'clips':results,'resolution':size,'world_span_m':span,'limitations':['Front triangle silhouette at three normalized phases, not a continuous motion or contact error bound. No claim of matching vertex correspondence.']}
