"""Manifest DAG, isolated build, budgets, atomic publication and selective packaging."""
from pathlib import Path
import shutil, tempfile, zipfile, os, json, hashlib
from dataclasses import dataclass
from . import __version__
from .common import require, fields, ident, json_read, json_write, sha, Context, integer, AssetError, safe_relative, json_decode
from .registry import recipes, available
from .publication import publish_directory, publish_file

@dataclass(frozen=True, init=False)
class ProjectDocument:
    """Immutable canonical manifest bytes with an explicit input directory."""
    parent: Path
    content: bytes

    def __init__(self, source_root, data):
        root=Path(source_root).resolve()
        require(root.is_dir(),'Source root must exist')
        try: content=(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
        except (ValueError,TypeError,RecursionError) as e: raise AssetError(f'Invalid manifest JSON: {e}') from e
        object.__setattr__(self,'parent',root)
        object.__setattr__(self,'content',content)

    @classmethod
    def from_file(cls, file):
        file=Path(file).resolve();raw=file.read_bytes()
        json_decode(raw.decode('utf-8'))
        obj=object.__new__(cls)
        object.__setattr__(obj,'parent',file.parent)
        object.__setattr__(obj,'content',raw)
        return obj

    @property
    def data(self): return json_decode(self.content)

    @property
    def digest(self): return hashlib.sha256(self.content).hexdigest()

    def write(self,target):
        """Save beside source inputs, without replacing an existing file."""
        target=Path(target).absolute()
        require(target.parent.resolve()==self.parent,'Compiled manifest must be saved in its source directory')
        fd,tmp=tempfile.mkstemp(prefix='.amt-compile-',dir=target.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(self.content)
            publish_file(tmp,target)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return target


def validate_asset(a,reg):
    """Validate one schema-1 asset structure, independently of graph resolution."""
    fields(a, ('id', 'kind', 'params', 'depends', 'budget'), ('id', 'kind', 'params'))
    name=ident(a['id'])
    require(isinstance(a['kind'],str) and a['kind'] in reg, f"Unknown recipe {a['kind']}")
    require(isinstance(a['params'],dict),'params must be object')
    deps=a.get('depends',[])
    require(isinstance(deps,list) and all(isinstance(x,str) for x in deps) and len(set(deps))==len(deps),'Invalid dependencies')
    fields(a.get('budget',{}),('max_bytes','max_triangles'))
    for key,value in a.get('budget',{}).items():integer(value,key,1,2**53-1)
    return name


def plan(file):
    if isinstance(file,ProjectDocument):data=file.data
    else:
        file = Path(file).resolve()
        data = json_read(file)
    fields(data, ('schema', 'assets'), ('schema', 'assets'))
    require(type(data['schema']) is int and data['schema'] == 1, 'Expected schema 1')
    assets = data['assets']
    require(isinstance(assets, list) and 1 <= len(assets) <= 512, '1..512 assets required')
    reg = recipes()
    byid = {}
    folded = set()
    for a in assets:
        name=validate_asset(a,reg)
        require(name.casefold() not in folded, 'Duplicate asset ID (case-insensitive)')
        folded.add(name.casefold())
        byid[name] = a
    order = []
    active = set()
    done = set()

    def visit(name):
        require(name in byid, f'Missing dependency: {name}')
        require(name not in active, f'Dependency cycle: {name}')
        if name in done:
            return
        active.add(name)
        for d in byid[name].get('depends', []):
            visit(d)
        active.remove(name)
        done.add(name)
        order.append(byid[name])
    for name in byid:
        visit(name)
    return (file, order, reg)

def selected_order(order, ids):
    byid={a['id']:a for a in order}
    require(ids is None or isinstance(ids, (list, tuple)), 'Selection must be a list of IDs')
    requested=list(byid) if ids is None else list(ids)
    require(all(isinstance(i,str) for i in requested), 'Selection must contain string IDs')
    require(requested and len(set(requested))==len(requested) and set(requested)<=set(byid), 'Select valid unique asset IDs')
    closure=set()
    def visit(i):
        if i not in closure:
            closure.add(i)
            for d in byid[i].get('depends',[]): visit(d)
    for i in requested: visit(i)
    return requested,[a for a in order if a['id'] in closure]


def build(file, target, *, selected_ids=None, profile=None):
    from time import perf_counter
    samples = []
    # Hash and parse the same immutable bytes; a manifest edit mid-build must not
    # change the reported source digest. Source asset files still need to be stable.
    if not isinstance(file,ProjectDocument):
        file=ProjectDocument.from_file(file)
    digest=file.digest
    file, order, reg = plan(file)
    if selected_ids is not None:
        _, order = selected_order(order, selected_ids)
    target = Path(target).absolute()
    require(not target.is_symlink() and not target.exists(), 'Output already exists; choose a fresh directory')
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.amt-', dir=target.parent))
    built = {}
    try:
        (staging / 'assets').mkdir()
        for a in order:
            started = perf_counter() if profile is not None else None
            name = a['id']
            recipe = reg[a['kind']]
            missing = [m for m in recipe.optional if not available(m)]
            require(not missing, f'{name}: missing optional backend {missing}')
            dest = staging / 'assets' / name
            dest.mkdir()
            ctx = Context(file.parent, dest, {d: built[d] for d in a.get('depends', [])})
            try:
                metadata = recipe.build(ctx, a['params'])
            except Exception as e:
                raise AssetError(f"{name} ({a['kind']}): {e}") from e
            json_write(dest / 'asset.json', metadata)
            files = [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(dest.iterdir()) if p.is_file()]
            total = sum((f['bytes'] for f in files))
            budget = a.get('budget', {})
            triangles = metadata.get('metrics', {}).get('scene_triangles', metadata.get('metrics', {}).get('triangles', 0))
            if 'max_bytes' in budget:
                require(total <= integer(budget['max_bytes'], 'max_bytes', 1, 2 ** 53 - 1), f'{name}: byte budget exceeded: {total}')
            if 'max_triangles' in budget:
                require(triangles <= integer(budget['max_triangles'], 'max_triangles', 1, 2 ** 53 - 1), f'{name}: triangle budget exceeded: {triangles}')
            built[name] = {'id': name, 'kind': a['kind'], 'depends': a.get('depends', []), 'bytes': total, 'files': files, 'metadata': metadata}
            if started is not None:
                samples.append({'id': name, 'kind': a['kind'], 'reason': 'fresh_build',
                                'seconds': round(perf_counter() - started, 6), 'output_bytes': total})
        manifest = {'schema': 1, 'amt_version': __version__, 'project_sha256': digest, 'assets': list(built.values())}
        json_write(staging / 'manifest.json', manifest)
        verify(staging)
        publish_directory(staging, target)
        if profile is not None:
            profile.extend(samples)
        return manifest
    finally:
        if staging.exists():
            shutil.rmtree(staging)

def verify(root):
    root = Path(root).resolve()
    require((root / 'manifest.json').is_file() and not (root / 'manifest.json').is_symlink(), 'Invalid manifest file')
    require((root / 'assets').is_dir() and not (root / 'assets').is_symlink(), 'Invalid assets directory')
    manifest = json_read(root / 'manifest.json')
    require(type(manifest['schema']) is int and manifest['schema'] == 1, 'Invalid output schema')
    require(isinstance(manifest['assets'], list) and 1 <= len(manifest['assets']) <= 512, 'Invalid manifest assets')
    require(type(manifest.get('selected_only', False)) is bool, 'Invalid selection flag')
    seen = set()
    folded = set()
    content = {}
    edges = {}
    total = 0
    for a in manifest['assets']:
        name = ident(a['id'])
        require(name.casefold() not in folded, 'Duplicate output asset')
        seen.add(name)
        folded.add(name.casefold())
        deps = a.get('depends', [])
        require(isinstance(deps, list) and all(isinstance(d,str) for d in deps) and len(set(deps)) == len(deps) and name not in deps, 'Invalid output dependencies')
        require(manifest.get('selected_only', False) or set(deps) <= seen, 'Missing or out-of-order output dependency')
        for dep in deps: ident(dep)
        edges[name]=deps
        base = root / 'assets' / name
        require(base.is_dir() and not base.is_symlink(), 'Invalid asset directory')
        require(isinstance(a['files'], list) and a['files'], 'Invalid file list')
        local = set()
        local_folded = set()
        for f in a['files']:
            fn = f['path']
            require(isinstance(fn,str) and fn not in ('', '.', '..') and '/' not in fn and '\\' not in fn and ':' not in fn and fn.casefold() not in local_folded, 'Invalid output filename')
            require(type(f['bytes']) is int and f['bytes'] >= 0, 'Invalid file byte count')
            local.add(fn)
            local_folded.add(fn.casefold())
            require(not (base / fn).is_symlink(), 'Output symlinks are not supported')
            p = safe_relative(base, fn)
            require(p.is_relative_to(root) and (not p.is_symlink()), 'Output path escaped')
            require(p.stat().st_size == f['bytes'] and sha(p) == f['sha256'], f"Integrity mismatch: {name}/{f['path']}")
            total += f['bytes']
            content.setdefault(f['sha256'], []).append({'asset': name, 'file': f['path'], 'bytes': f['bytes']})
        require('asset.json' in local and json_read(base / 'asset.json') == a['metadata'], f'Metadata mismatch: {name}')
        require({p.name for p in base.iterdir()} == local, f'Untracked files: {name}')
        require(sum((f['bytes'] for f in a['files'])) == a['bytes'], f'Byte total mismatch: {name}')
    require({p.name for p in (root / 'assets').iterdir()} == seen, 'Untracked assets')
    # Selected packages may omit dependencies or list them in arbitrary order,
    # but their included subgraph must remain acyclic.
    done=set();active=set()
    def visit(name):
        require(name not in active, 'Output dependency cycle')
        if name in done:return
        active.add(name)
        for dep in edges[name]:
            if dep in edges:visit(dep)
        active.remove(name);done.add(name)
    for name in edges:visit(name)
    duplicates = [v for v in content.values() if len(v) > 1]
    return {'assets': len(seen), 'bytes': total, 'duplicate_files': duplicates, 'duplicate_bytes': sum(((len(v) - 1) * v[0]['bytes'] for v in duplicates))}

def package(root, target, ids):
    root = Path(root).resolve()
    target = Path(target).absolute()
    require(not target.exists() and not target.is_symlink(), 'Package already exists')
    target = target.resolve()
    require(not target.is_relative_to(root), 'Package must be outside build directory')
    verify(root)
    manifest = json_read(root / 'manifest.json')
    byid = {a['id']: a for a in manifest['assets']}
    require(isinstance(ids,(list,tuple)) and ids and all(isinstance(i,str) for i in ids) and len(set(ids)) == len(ids) and (set(ids) <= set(byid)), 'Select valid unique asset IDs')
    selected = [byid[name] for name in ids]
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.amt-pack-', dir=target.parent)
    os.close(fd)
    try:
        import json
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            def entry_info(name):
                info = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                return info
            def entry(name, data):
                z.writestr(entry_info(name), data, compresslevel=6)
            entry('manifest.json', json.dumps({**manifest, 'assets': selected, 'selected_only': True}, indent=2, ensure_ascii=False))
            for a in selected:
                for f in a['files']:
                    info = entry_info(f"assets/{a['id']}/{f['path']}")
                    info.file_size = f['bytes']
                    with (root / 'assets' / a['id'] / f['path']).open('rb') as src, z.open(info, 'w') as dst:
                        digest=hashlib.sha256(); size=0
                        for chunk in iter(lambda:src.read(1024*1024),b''):
                            digest.update(chunk);size+=len(chunk);dst.write(chunk)
                        require(size==f['bytes'] and digest.hexdigest()==f['sha256'], f'File changed during packaging: {a["id"]}/{f["path"]}')
        with zipfile.ZipFile(tmp) as z:
            require(z.testzip() is None, 'ZIP validation failed')
        publish_file(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return {'assets': ids, 'bytes': target.stat().st_size, 'path': str(target)}
