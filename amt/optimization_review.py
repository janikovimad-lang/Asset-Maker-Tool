"""Read-only duplicate inventory across verified AMT output assets."""
from pathlib import Path
import hashlib
from .project import verify
from .common import json_read, require
from .glb import read


def inventory(root):
    root=Path(root);integrity=verify(root);manifest=json_read(root/'manifest.json'); images={}; payloads={}
    for a in manifest['assets']:
        for f in a['files']:
            if not f['path'].lower().endswith('.glb'):continue
            d,b=read(root/'assets'/a['id']/f['path']);views=d.get('bufferViews',[])
            for i,img in enumerate(d.get('images',[])):
                if 'bufferView' not in img:continue
                v=views[img['bufferView']];off=v.get('byteOffset',0);n=v['byteLength'];require(v['buffer']==0 and 0<=off<=len(b)-n,'Invalid image buffer')
                digest=hashlib.sha256(b[off:off+n]).hexdigest();images.setdefault(digest,[]).append({'asset':a['id'],'file':f['path'],'image':i,'bytes':n})
    groups=[g for g in images.values() if len(g)>1]
    return {'assets':integrity['assets'],'bytes':integrity['bytes'],'duplicate_files':integrity['duplicate_files'],'duplicate_file_bytes':integrity['duplicate_bytes'],'identical_embedded_images':groups,'repeated_image_reference_bytes':sum((len(g)-1)*g[0]['bytes'] for g in groups),'limitations':['Read-only inventory. Embedded image counts include repeated references, not necessarily duplicate stored bytes. Do not add these figures to whole-file duplicates. No cross-GLB externalization.']}
