"""Conservative optimization of core glTF 2.0; no external runtime dependencies."""
from copy import deepcopy
from pathlib import Path
import hashlib, json, shutil
import numpy as np
from .common import require, number
from .glb import read, inspect, Writer
from .character_assets import accessor, audit


def core_only(doc):
    # Unknown extension reference layouts cannot be safely remapped.
    def walk(v):
        if isinstance(v, dict):
            require(not v.get('extensions') and not v.get('extensionsUsed') and not v.get('extensionsRequired'),
                    'Optimization supports core glTF only; extensions require a dedicated optimizer')
            for k, x in v.items():
                if k != 'extras': walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    walk(doc)
    require(len(doc.get('buffers', [])) == 1, 'Single buffer required')


def access_refs(d):
    """Mutable (container, key) reference slots for the core schema."""
    for m in d.get('meshes', []):
        for p in m['primitives']:
            for k in p['attributes']: yield p['attributes'], k, 'attribute'
            if 'indices' in p: yield p, 'indices', 'indices'
            for target in p.get('targets', []):
                for k in target: yield target, k, 'morph'
    for s in d.get('skins', []):
        if 'inverseBindMatrices' in s: yield s, 'inverseBindMatrices', 'skin'
    for a in d.get('animations', []):
        for s in a['samplers']:
            yield s, 'input', 'animation'
            yield s, 'output', 'animation'


def material_texture_refs(d):
    for m in d.get('materials', []):
        p = m.get('pbrMetallicRoughness', {})
        for container, keys in [(p, ('baseColorTexture','metallicRoughnessTexture')), (m, ('normalTexture','occlusionTexture','emissiveTexture'))]:
            for key in keys:
                if key in container: yield container[key], 'index'


def remap(d, name, slots, prune=True):
    """Prune unreferenced items and deduplicate exact JSON descriptors only."""
    if name not in d: return
    old = d[name]; used = {c[k] for c,k in slots}
    require(all(type(i) is int and 0 <= i < len(old) for i in used), f'Invalid {name} reference')
    new, mapping, seen = [], {}, {}
    for i, item in enumerate(old):
        if prune and i not in used: continue
        key = json.dumps(item, sort_keys=True, separators=(',',':'), allow_nan=False)
        if key not in seen:
            seen[key] = len(new); new.append(item)
        mapping[i] = seen[key]
    for c,k in slots: c[k] = mapping[c[k]]
    if new: d[name] = new
    else: d.pop(name, None)


def compact_views(d, data):
    old = d.get('bufferViews', []); new = []; blob = bytearray(); seen = {}; mapping = {}
    slots = [(a,'bufferView') for a in d.get('accessors', []) + d.get('images', []) if 'bufferView' in a]
    for i in sorted({c[k] for c,k in slots}):
        require(type(i) is int and 0 <= i < len(old), 'Invalid bufferView reference')
        v = deepcopy(old[i]); off = v.pop('byteOffset', 0); n = v['byteLength']
        require(v['buffer'] == 0 and n > 0 and 0 <= off <= len(data)-n, 'Invalid bufferView')
        raw = bytes(data[off:off+n]); key = (json.dumps(v, sort_keys=True), hashlib.sha256(raw).digest())
        if key in seen:
            j=seen[key]; q=new[j]; require(blob[q['byteOffset']:q['byteOffset']+n] == raw, 'Unexpected hash collision')
        else:
            blob.extend(b'\0' * (-len(blob)%4)); v['byteOffset']=len(blob); blob.extend(raw)
            j=len(new); new.append(v); seen[key]=j
        mapping[i]=j
    for c,k in slots: c[k]=mapping[c[k]]
    d['bufferViews']=new; return blob


def reduce_linear(t, v, tolerance):
    """Piecewise-linear simplification. Original sample residual bounds the continuous segment error."""
    t=np.asarray(t,dtype=np.float64); v=np.asarray(v,dtype=np.float64)
    require(t.ndim==1 and v.ndim==2 and len(t)==len(v) and len(t)>0 and np.isfinite(t).all() and np.isfinite(v).all() and (np.diff(t)>0).all(), 'Invalid keys')
    if len(t)<3: return np.arange(len(t)), 0.0
    keep={0,len(t)-1}; stack=[(0,len(t)-1)]
    while stack:
        a,b=stack.pop()
        if b-a<=1: continue
        w=(t[a+1:b]-t[a])/(t[b]-t[a]); pred=v[a]+w[:,None]*(v[b]-v[a]); err=np.linalg.norm(v[a+1:b]-pred,axis=1); k=int(np.argmax(err))
        if err[k]>tolerance:
            k+=a+1; keep.add(k); stack.extend([(a,k),(k,b)])
    ids=np.array(sorted(keep)); pred=np.stack([np.interp(t,t[ids],v[ids,i]) for i in range(v.shape[1])],axis=1)
    return ids, float(np.linalg.norm(v-pred,axis=1).max())


def reduce_rotation(t, v, tolerance_deg):
    """Opt-in angular simplification; check keys and quarter points, not a continuous bound."""
    from scipy.spatial.transform import Rotation, Slerp
    t=np.asarray(t,float); r=Rotation.from_quat(v)
    at=np.sort(np.r_[t, *(t[:-1]+np.diff(t)*f for f in (.25,.5,.75))]); original=Slerp(t,r)(at)
    keep={0,len(t)-1}; stack=[(0,len(t)-1)]
    while stack:
        a,b=stack.pop()
        if b-a<=1: continue
        at_local=at[(at>=t[a])&(at<=t[b])]; expected=Slerp(t[a:b+1],r[a:b+1])(at_local); estimate=Slerp(t[[a,b]],r[[a,b]])(at_local)
        errors=np.rad2deg((expected.inv()*estimate).magnitude()); k=int(np.argmax(errors))
        if errors[k]>tolerance_deg:
            j=int(np.clip(np.searchsorted(t,at_local[k]),a+1,b-1)); keep.add(j);stack.extend([(a,j),(j,b)])
    ids=np.array(sorted(keep)); estimate=Slerp(t[ids],r[ids])(at); error=float(np.rad2deg((original.inv()*estimate).magnitude()).max())
    if error>tolerance_deg: return np.arange(len(t)),0.
    return ids,error


def simplify_animation(w, translation_tol, scale_tol, rotation_tol):
    d=w.doc; reports=[]
    for a in d.get('animations', []):
        for i,s in enumerate(a['samplers']):
            paths={c['target']['path'] for c in a['channels'] if c['sampler']==i}; method=s.get('interpolation','LINEAR')
            if len(paths)!=1 or method not in ('LINEAR','STEP'): continue
            path=next(iter(paths)); ai,ao=d['accessors'][s['input']],d['accessors'][s['output']]
            if path not in ('translation','rotation','scale') or ai['componentType']!=5126 or ao['componentType']!=5126 or ai['type']!='SCALAR' or ao['type']!=('VEC4' if path=='rotation' else 'VEC3'): continue
            if 'bufferView' not in ai or 'bufferView' not in ao or ai.get('extras') or ao.get('extras'): continue
            t=accessor(d,w.data,s['input']).ravel().copy(); v=accessor(d,w.data,s['output']).copy()
            require(len(t)==len(v) and len(t)>0 and t[0]>=0 and (np.diff(t)>0).all(),'Invalid animation keys')
            if len(t)<3: continue
            err=0.
            if method=='STEP':
                ids=np.r_[0,np.flatnonzero(np.any(v[1:]!=v[:-1],axis=1))+1,len(t)-1]; ids=np.unique(ids)
            elif path=='rotation':
                # Default only constant quaternions; approximate rotation reduction is explicit opt-in.
                if np.all(v==v[0]): ids=np.array([0,len(t)-1])
                elif rotation_tol>0: ids,err=reduce_rotation(t,v,rotation_tol)
                else: continue
            else:
                ids,err=reduce_linear(t,v,translation_tol if path=='translation' else scale_tol)
            if len(ids)==len(t): continue
            s['input']=w.accessor(t[ids],'time'); s['output']=w.accessor(v[ids],path)
            reports.append({'clip':a.get('name',''),'sampler':i,'path':path,'interpolation':method,'before':len(t),'after':len(ids),'max_local_error':err,'error_unit':'degrees (sampled)' if path=='rotation' else 'm' if path=='translation' else 'scale factor'})
    return reports


def resize_embedded(w, maximum):
    """Explicit opt-in: resize only recognized, single-role, plain embedded PNG/JPEG images."""
    from hashlib import sha256
    from io import BytesIO
    from PIL import Image
    from .asset_optimize import resize_image
    d=w.doc; roles={};reports=[]
    for m in d.get('materials',[]):
        p=m.get('pbrMetallicRoughness',{})
        for c,key,role in [(p,'baseColorTexture','color'),(m,'emissiveTexture','color'),(p,'metallicRoughnessTexture','data'),(m,'occlusionTexture','data'),(m,'normalTexture','normal')]:
            if key in c:
                tx=d['textures'][c[key]['index']];roles.setdefault(tx.get('source'),set()).add(role)
    for i,img in enumerate(d.get('images',[])):
        report={'image':i,'status':'skipped'};reports.append(report)
        if 'bufferView' not in img or len(roles.get(i,()))!=1:
            report['reason']='not embedded or conflicting/unknown role';continue
        role=next(iter(roles[i]));v=d['bufferViews'][img['bufferView']];off=v.get('byteOffset',0);raw=bytes(w.data[off:off+v['byteLength']]);
        with Image.open(BytesIO(raw)) as im:
            report.update(role=role,before_size=list(im.size),before_bytes=len(raw))
            if max(im.size)<=maximum:report.update(status='unchanged',reason='already within limit');continue
            if im.format == 'PNG' and raw[24] != 8:
                report['reason'] = 'PNG precision requires a native decoder; preserved original'
                continue
            if im.mode not in ('RGB','RGBA','L') or getattr(im,'n_frames',1)!=1 or im.info or (role=='normal' and im.mode!='RGB') or (role=='color' and im.mode not in ('RGB','RGBA')):
                report['reason']='unsupported mode or image metadata; preserve source';continue
            scale=maximum/max(im.size);size=tuple(max(1,round(n*scale)) for n in im.size);result=resize_image(im,size,role);buf=BytesIO();result.save(buf,format='PNG',optimize=True);payload=buf.getvalue()
            if len(payload)>=len(raw):report['reason']='resized image not smaller';continue
            img['bufferView']=w.view(payload);img['mimeType']='image/png';report.update(status='resized',after_size=list(size),after_bytes=len(payload),before_sha256=sha256(raw).hexdigest(),after_sha256=sha256(payload).hexdigest())
    return reports


def optimize(src, dst, *, reduce_keys=False, translation_tol=0., scale_tol=0., rotation_tol=0., max_texture_size=None):
    src,dst=Path(src),Path(dst); require(src.resolve()!=dst.resolve(),'Source and destination must differ')
    before=inspect(src); original,blob=read(src); core_only(original)
    if before['skinned']: audit(src)
    d=deepcopy(original); w=Writer(); w.doc=d; w.data=bytearray(blob)
    reports=simplify_animation(w,translation_tol,scale_tol,rotation_tol) if reduce_keys else []
    image_reports=resize_embedded(w,max_texture_size) if max_texture_size is not None else []
    refs=list(access_refs(d)); roles={}
    for c,k,r in refs: roles.setdefault(c[k],set()).add(r)
    count=0
    for i,role in roles.items():
        a=d['accessors'][i]
        if role=={'indices'} and a['componentType']==5125 and a['type']=='SCALAR' and 'bufferView' in a and not a.get('normalized'):
            arr=accessor(d,w.data,i).copy()
            if arr.max()<=65534:
                a['bufferView']=w.view(arr.astype('<u2').tobytes(),34963); a['componentType']=5123; a.pop('byteOffset',None); count+=1
    remap(d,'accessors',[(c,k) for c,k,_ in refs]); data=compact_views(d,w.data)
    # Now duplicate views have identical indices; repeat accessor deduplication.
    remap(d,'accessors',[(c,k) for c,k,_ in access_refs(d)])
    # Preserve material names/extras; only identical descriptors are merged. Do not remove meshes/nodes.
    remap(d,'images',[(t,'source') for t in d.get('textures',[]) if 'source' in t],prune=False)
    remap(d,'samplers',[(t,'sampler') for t in d.get('textures',[]) if 'sampler' in t],prune=False)
    remap(d,'textures',list(material_texture_refs(d)))
    matrefs=[(p,'material') for m in d.get('meshes',[]) for p in m['primitives'] if 'material' in p]
    remap(d,'materials',matrefs)
    remap(d,'textures',list(material_texture_refs(d)))
    remap(d,'images',[(t,'source') for t in d.get('textures',[]) if 'source' in t])
    remap(d,'samplers',[(t,'sampler') for t in d.get('textures',[]) if 'sampler' in t])
    w.data=compact_views(d,data); w.write(dst)
    after=inspect(dst)
    for key in ('nodes','skins','clips','scene_triangles','triangles','vertices','bounds'):
        require(before[key]==after[key],f'Optimization changed {key}')
    if after['skinned']: audit(dst)
    # Never publish a larger asset; fallback keeps all original data and keys.
    fallback=after['bytes']>before['bytes']
    if fallback:
        shutil.copyfile(src,dst); after=inspect(dst); reports=[]; image_reports=[]; count=0
    end,_=read(dst)
    return {'before_bytes':before['bytes'],'after_bytes':after['bytes'],'saved_bytes':before['bytes']-after['bytes'],
            'before_counts':{k:len(original.get(k,[])) for k in ('accessors','bufferViews','images','textures','materials')},
            'after_counts':{k:len(end.get(k,[])) for k in ('accessors','bufferViews','images','textures','materials')},
            'uint16_indices':count,'key_reductions':reports,'image_changes':image_reports,'fallback_original':fallback,'metrics':after,
            'limitations':['Core glTF only. No mesh simplification. Embedded texture resizing is explicit opt-in and may skip unsupported images. Opaque extras preserved, but custom references inside extras cannot be remapped. Animation error is local, not world-space deformation; angular error is sampled at original keys and quarter points, not continuously bounded.']}
