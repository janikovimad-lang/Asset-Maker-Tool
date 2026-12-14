"""Measured file metrics shared by optimization and production review (schema 1)."""
from io import BytesIO
from pathlib import Path
from PIL import Image
from .common import sha
from .glb import inspect, read


def _model_structure(doc):
    meshes = doc.get('meshes', [])
    nodes = doc.get('nodes', [])
    return {'meshes': len(meshes), 'mesh_nodes': sum('mesh' in n for n in nodes),
            'node_primitive_references': sum(len(meshes[n['mesh']]['primitives'])
                                             for n in nodes if 'mesh' in n)}


def _image_sample_bytes(im):
    if im.format == 'PNG' and im.fp is not None:
        position = im.fp.tell()
        im.fp.seek(24)
        depth, kind = im.fp.read(2)
        im.fp.seek(position)
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind]
        return im.height * ((im.width * depth * channels + 7) // 8)
    bytes_per_pixel = {'L': 1, 'LA': 2, 'RGB': 3, 'RGBA': 4, 'I;16': 2,
                       'I;16L': 2, 'I;16B': 2}.get(im.mode)
    return im.width * im.height * bytes_per_pixel if bytes_per_pixel else None


def file_metrics(path):
    p = Path(path)
    result = {'bytes': p.stat().st_size, 'sha256': sha(p), 'format': p.suffix.lower().lstrip('.')}
    if p.suffix.lower() == '.glb':
        m = inspect(p); d, b = read(p)
        images = []
        for i, im in enumerate(d.get('images', [])):
            entry = {'index': i, 'size': None}
            if 'bufferView' in im:
                v = d['bufferViews'][im['bufferView']]; start = v.get('byteOffset', 0)
                entry['bytes']=v['byteLength']
                try:
                    with Image.open(BytesIO(b[start:start+v['byteLength']])) as image:
                        entry['size']=list(image.size)
                        entry['uncompressed_sample_bytes']=_image_sample_bytes(image)
                except (OSError,ValueError) as exc:
                    entry['warning']=f'Image dimensions unavailable: {exc}'
            images.append(entry)
        keys = sum(d['accessors'][a['samplers'][c['sampler']]['input']]['count']
                   for a in d.get('animations', []) for c in a['channels'])
        samples = [i.get('uncompressed_sample_bytes') for i in images]
        result.update(type='model', triangles=m['scene_triangles'], unique_triangles=m['triangles'],
                      vertices=m['vertices'], **_model_structure(d),
                      uncompressed_sample_bytes=sum(samples) if None not in samples else None,
                      materials=len(d.get('materials', [])), textures=len(d.get('textures', [])),
                      images=images, texture_edge=max((max(i['size']) for i in images if i['size']), default=0) if all(i['size'] for i in images) else None,
                      animation_keys=keys, clips=m['clips'], skins=m['skins'],
                      joints=sum(len(s['joints']) for s in d.get('skins', [])), bounds=m['bounds'], warnings=m['warnings'])
    elif p.suffix.lower() == '.png':
        with Image.open(p) as im:
            storage = _image_sample_bytes(im)
            im.load()
            result.update(type='image', size=list(im.size), texture_edge=max(im.size), mode=im.mode,
                          uncompressed_sample_bytes=storage)
    elif p.suffix.lower() == '.wav':
        from .audio_review import inspect_audio
        import wave
        result['type']='audio'
        try:
            with wave.open(str(p), 'rb') as w:
                result.update(sample_rate=w.getframerate(), frames=w.getnframes(), channels=w.getnchannels(), bits=w.getsampwidth()*8, duration_s=w.getnframes()/w.getframerate())
        except (wave.Error, EOFError) as exc:
            result['metric_warning']=f'PCM header metrics unavailable: {exc}'
        try:
            result['analysis'] = inspect_audio(p)
            result['analysis'].pop('file', None)
        except (ValueError,TypeError,IndexError,OSError,RuntimeError) as exc:
            result['metric_warning']='; '.join(filter(None,[result.get('metric_warning'),f'Audio analysis unavailable: {exc}']))
    elif p.suffix.lower() in ('.flac', '.ogg'):
        result['type'] = 'audio'
        try:
            import soundfile as sf
            with sf.SoundFile(p) as f:
                result.update(sample_rate=f.samplerate, frames=f.frames, channels=f.channels, duration_s=f.frames/f.samplerate, subtype=f.subtype, metadata_reader='libsndfile (header, not independent PCM validation)')
        except (ImportError, RuntimeError, OSError) as exc:
            result['metric_warning'] = f'Compressed audio metrics unavailable: {exc}'
    else:
        result['type'] = 'other'
    return result


def metric_changes(before, after):
    changes = {}
    for key in ('bytes','triangles','unique_triangles','vertices','meshes','mesh_nodes','node_primitive_references','uncompressed_sample_bytes','materials','textures','texture_edge','animation_keys','skins','joints','frames','sample_rate','channels','duration_s'):
        a, b = before.get(key), after.get(key)
        if a is not None and b is not None:
            changes[key] = {'before': a, 'after': b, 'delta': b-a, 'percent': (100*(b-a)/a if a else None)}
    return changes
