"""Versioned read-only view over real files in a verified AMT output."""
from pathlib import Path
import math
import struct
import wave

from PIL import Image

from .common import integer, json_read, require
from .fluid_decode_contract import PNG_HEADER, _map_contract, _timeline_contract


def _png(path, spec):
    channels_by_type = {0: ['Y'], 2: ['R', 'G', 'B'], 3: ['index'],
                        4: ['Y', 'A'], 6: ['R', 'G', 'B', 'A']}
    with path.open('rb') as stream:
        header = stream.read(29)
    require(len(header) == 29 and header[:16] == PNG_HEADER + b'\x00\x00\x00\x0dIHDR',
            f'Expected PNG IHDR: {path.name}')
    w, h, bits, color_type = struct.unpack('>IIBB', header[16:26])
    channels = channels_by_type.get(color_type)
    require(channels is not None, f'Unsupported PNG channel layout: {path.name}')
    with Image.open(path) as image:
        require(image.format == 'PNG' and image.size == (w, h) and image.n_frames == 1,
                f'Expected single-image PNG: {path.name}')
        actual_mode = image.mode
    require(bits == spec.get('bits_per_channel', bits), f'PNG depth mismatch: {path.name}')
    require(actual_mode == spec.get('mode', actual_mode), f'PNG mode mismatch: {path.name}')
    if 'size_px' in spec:
        require([w, h] == list(spec['size_px']), f'PNG dimensions mismatch: {path.name}')
    semantics = spec.get('channels', channels)
    require(len(semantics) == len(channels), f'PNG channel mismatch: {path.name}')
    for rect in spec.get('rects', []):
        x, y, rw, rh = rect['xywh']
        require(all(type(v) is int for v in (x, y, rw, rh)) and
                0 <= x < x + rw <= w and 0 <= y < y + rh <= h,
                f'Frame rectangle outside {path.name}')
    return {'format': 'PNG', 'size_px': [w, h], 'bits_per_channel': bits,
            'stored_channels': channels, 'channels': semantics, 'decoder_mode': actual_mode,
            'uncompressed_sample_bytes': h * ((w * bits * len(channels) + 7) // 8)}


def _model(path):
    from .glb import read, inspect
    from .character_assets import accessor
    doc, blob = read(path)
    metrics = inspect(path)
    from .quality_metrics import _model_structure
    clips = []
    for i, animation in enumerate(doc.get('animations', [])):
        times = [accessor(doc, blob, sampler['input']).ravel() for sampler in animation['samplers']]
        require(times and all(len(t) and t[0] >= 0 and
                all(math.isfinite(x) for x in t) and all(t[1:] > t[:-1]) for t in times),
                f'Invalid clip timestamps at #{i}')
        start, end = min(float(t[0]) for t in times), max(float(t[-1]) for t in times)
        clips.append({'index': i, 'selector': f'#{i}', 'name': animation.get('name'),
                      'start_s': start, 'end_s': end, 'key_span_s': end - start,
                      'duration_s': end, 'channels': len(animation['channels'])})
    return {'format': 'GLB', 'container_version': 2, 'clips': clips,
            'storage_metrics': {'vertices': metrics['vertices'], 'triangles': metrics['triangles'],
                                'scene_triangles': metrics['scene_triangles'], **_model_structure(doc),
                                'materials': len(doc.get('materials', [])), 'skin_count': metrics['skins']}}


def _audio(path):
    if path.suffix.lower() == '.wav':
        with wave.open(str(path), 'rb') as audio:
            rate, frames = audio.getframerate(), audio.getnframes()
            width, channels = audio.getsampwidth(), audio.getnchannels()
            remaining = frames
            while remaining:
                n = min(remaining, 65536)
                require(len(audio.readframes(n)) == n * width * channels, f'Truncated PCM: {path.name}')
                remaining -= n
        return {'format': 'WAV', 'codec': 'PCM', 'sample_rate_hz': rate, 'frames': frames,
                'channels': channels, 'bits_per_sample': width * 8, 'duration_s': frames / rate}
    if path.suffix.lower() == '.flac':
        with path.open('rb') as stream:
            header = stream.read(42)
        require(len(header) == 42 and header[:4] == b'fLaC' and header[4] & 127 == 0
                and header[5:8] == b'\x00\x00\x22', 'Invalid FLAC STREAMINFO')
        packed = int.from_bytes(header[18:26], 'big')
        rate, frames = packed >> 44, packed & ((1 << 36) - 1)
        require(rate and frames, 'FLAC stream must declare its sample rate and frame count')
        return {'format': 'FLAC', 'codec': 'FLAC', 'sample_rate_hz': rate, 'frames': frames,
                'channels': ((packed >> 41) & 7) + 1, 'bits_per_sample': ((packed >> 36) & 31) + 1,
                'duration_s': frames / rate, 'timing_source': 'STREAMINFO'}
    try:
        import soundfile
    except ImportError as error:
        raise ValueError('Install optional soundfile to inspect decoded Ogg Vorbis timing') from error
    audio = soundfile.info(str(path))
    require(audio.format == 'OGG' and audio.subtype == 'VORBIS', 'Expected Ogg Vorbis')
    return {'format': audio.format, 'codec': audio.subtype, 'sample_rate_hz': audio.samplerate,
            'frames': audio.frames, 'channels': audio.channels, 'bits_per_sample': None,
            'duration_s': audio.duration, 'timing_source': 'libsndfile'}


def _roles(m, tracked_file):
    family = m['type']
    if family == 'material':
        spaces = m.get('color_space', {})
        roles = {role: {'file': file, 'color_space': spaces.get(role, 'linear'), 'bits_per_channel': 8, 'size_px': m['size']}
                 for role, file in m['maps'].items()}
        if 'normal' in roles:
            roles['normal'].update(basis='OpenGL +Y tangent space', decode='signed')
        if 'orm' in roles:
            orm = m['orm_channels']
            roles['orm']['channels'] = [orm[ch] for ch in 'RGB']
        if 'basecolor' in roles and m.get('alpha_mode') is not None:
            roles['basecolor']['alpha_mode'] = m['alpha_mode']
        if 'basecolor' in roles and m.get('alpha_mode') in ('MASK', 'BLEND'):
            roles['basecolor'].update(alpha='straight linear coverage',
                                      alpha_cutoff=m['alpha_cutoff'] if m['alpha_mode'] == 'MASK' else None,
                                      channels=['R', 'G', 'B', 'A'])
        h = m.get('height')
        if h:
            roles['height'] = {'file': h['file'], 'bits_per_channel': 16, 'color_space': 'linear',
                               'channels': ['height'], 'unit': 'm', 'offset': h['min_m'],
                               'scale': h['max_m'] - h['min_m'], 'size_px': m['size']}
        roles.update({f'mask_{i}': {'file': f, 'color_space': 'linear', 'size_px': m['size']}
                      for i, f in enumerate(m.get('masks', []), 1)})
        return roles
    if family == 'model':
        spatial = {k: m[k] for k in ('units', 'up', 'front', 'handedness', 'origin') if k in m}
        roles = {'model': {'file': m['file'], **spatial}}
        if 'surface_anchors' in m:
            roles['model']['surface_anchors'] = m['surface_anchors']
        roles.update({f'lod_{i}': {'file': level['file'], **spatial}
                      for i, level in enumerate(m.get('lods', [])) if level['file'] != m['file']})
        return roles
    if family == 'audio':
        takes = m.get('takes')
        roles = ({f'take_{i}': {'file': take['file'], 'loop': m.get('loop')}
                  for i, take in enumerate(takes, 1)} if takes is not None else
                 {'audio': {'file': m['file'], 'loop': m.get('loop')}})
        for i, group in enumerate(m.get('stems',[]),1):
            for stem in group['stems']:
                roles[f"stem_{i}_{stem['name']}"]={'file':stem['file'],'loop':group['loop'],'pre_master':True,'shared_gain':group['gain']}
        return roles
    if 'fluid_authoring' in m:
        fluid = json_read(tracked_file(m['fluid_authoring']['integration']))
        decode = fluid.get('decode') or _map_contract(fluid)
        timeline = fluid.get('timeline') or _timeline_contract(fluid)
        roles = {r: {**v, 'size_px': decode['atlas_size_px'], 'rects': fluid['frames'],
                     'timeline': timeline, 'tile_origin': decode['tile_origin'], 'color_space': v.get('rgb_transfer', v.get('transfer'))}
                 for r, v in decode['roles'].items()}
        roles['mesh'] = {**fluid['mesh'], **fluid['coordinate_system']}
        if fluid.get('splash'):
            splash = fluid['splash']
            roles['droplet_sprite'] = {'file': splash['atlas'], 'color_space': 'sRGB', 'alpha': 'straight', 'bits_per_channel': 8,
                                       'rects': splash['sprites'], 'size_px': splash['size']}
            roles['droplet_trajectories'] = {'file': splash['file'], 'format': 'JSON', 'units': 'm, m/s, s'}
        return roles
    if family in ('flipbook', 'sprite_atlas'):
        atlas = m.get('atlas_contract', {})
        roles = atlas.get('roles', {}).copy()
        if not roles:
            roles = {'beauty': {'file': m['file'], 'rgb': m['color_space'], 'alpha': m.get('alpha')}}
            for view, files in m.get('views', {}).items():
                roles[f'beauty_{view}'] = {**roles['beauty'], 'file': files['file']}
                if 'emission' in files:
                    roles[f'emission_{view}'] = {'file': files['emission'], 'rgb': 'sRGB',
                                                'encoding': m['emission_encoding']}
        rects = m.get('frames', m.get('sprites'))
        timeline = atlas.get('timeline')
        if timeline is None and 'fps' in m:
            timeline = {'mode': 'periodic' if m.get('loop') else 'one_shot',
                        'frame_interval_s': 1 / m['fps'], 'duration_s': len(rects) / m['fps']}
        return {r: {**v, 'color_space': v.get('rgb'), 'bits_per_channel': 8, 'size_px': m['size'],
                    'rects': rects, 'timeline': timeline, 'tile_origin': 'top_left'} for r, v in roles.items()}
    if family == 'sprite':
        return {'sprite': {'file': m['file'], 'size_px': m['size'], 'alpha': 'straight',
                           'pivot_pixels': m.get('pivot_pixels'), 'color_space': m.get('color_space')}}
    require(family == 'texture', f'Unsupported export family: {family}')
    role = m.get('role')
    spec = {'file': m['file'], 'semantic': m.get('semantic', role), 'channel_sources': m.get('channels'),
            'color_space': m.get('color_space', {'color': 'sRGB', 'normal': 'linear'}.get(role)),
            'basis': m.get('normal_y')}
    if spec['semantic'] == 'normal':
        spec['decode'] = 'signed'
    return {'texture': spec}


def _sample(path, spec, x, y):
    with Image.open(path) as image:
        pixel = image.getpixel((x, y))
    raw = list(pixel) if isinstance(pixel, tuple) else [pixel]
    if spec['decoder_mode'] == 'P' or spec['bits_per_channel'] < 8:
        require(False, 'Texel sampling requires non-indexed, byte-aligned PNG')
    require(spec['bits_per_channel'] != 16 or len(raw) == 1,
            'This decoder exposes 16-bit RGB/RGBA as 8-bit; use a native 16-bit decoder')
    normalized = [v / ((1 << spec['bits_per_channel']) - 1) for v in raw]
    result = {'raw': raw, 'unorm': normalized, 'atlas_xy_px': [x, y]}
    if spec.get('color_space') == 'sRGB':
        color = normalized[:3] if len(normalized) >= 3 else normalized[:1] * 3
        rgb = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055)**2.4 for v in color]
        gain = spec.get('linear_gain', 1)
        result['linear_rgb'] = [v * gain for v in rgb]
        if spec.get('alpha') and len(normalized) == 4:
            result['linear_alpha'] = normalized[3]
    if spec.get('unit') == 'm':
        result['metres'] = spec['offset'] + normalized[0] * spec['scale']
    if spec.get('decode') == 'signed' or spec.get('components') == '2 * unorm - 1':
        result['signed_components'] = [2 * v - 1 for v in normalized[:3]]
    if 'velocity_scale_m_s' in spec:
        result['velocity_components_m_s'] = [(2 * v - 1) * spec['velocity_scale_m_s'] for v in normalized[:2]]
        result['magnitude_m_s'] = normalized[2] * spec['magnitude_unorm_divisor_m_s']
    return result


def _describe_export(root, asset, *, role=None, frame=None, texel=None, clip=None):
    """Report versioned roles using the selected asset from a verified bundle."""
    files = {f['path']: f for f in asset['files']}
    base = Path(root) / 'assets' / asset['id']
    def tracked_file(name):
        require(isinstance(name, str) and name in files, f'Role points to an untracked file: {name}')
        return base / name
    m = asset['metadata']
    specs = _roles(m, tracked_file)
    require(role is None or role in specs, f'Unknown role: {role}; available: {", ".join(specs)}')
    require(all(v is None for v in (frame, texel, clip)) or role is not None,
            'Select a role before asking for a frame, texel or clip')
    roles = {}
    seen = {}
    for key, spec in specs.items():
        if role is not None and key != role:
            continue
        path = tracked_file(spec['file'])
        if path.suffix.lower() == '.png':
            info = _png(path, spec)
        elif path.suffix.lower() == '.glb':
            info = _model(path)
        elif path.suffix.lower() in ('.wav', '.flac', '.ogg'):
            info = _audio(path)
        else:
            require(spec.get('format') == 'JSON', f'Unsupported payload format: {path.name}')
            json_read(path)
            info = {'format': 'JSON'}
        roles[key] = {**spec, **info, **files[path.name]}
        seen[path.name] = info.get('uncompressed_sample_bytes', 0)
    derived = m.get('material_optimization', m.get('optimization'))
    if derived is None and m.get('report') and ('optimize' in asset['kind'] or
                                                asset['kind'] in ('audio.compress', 'animation.reduce')):
        derived = json_read(tracked_file(m['report']))
    result = {'schema': 1, 'asset': asset['id'], 'kind': asset['kind'], 'family': asset['family'],
              'depends': asset['depends'], 'provenance': m.get('provenance'), 'derived': derived,
              'tile_m': m.get('tile_m'), 'asset_stored_bytes': asset['bytes'], 'roles': roles,
              'reported_png_uncompressed_sample_bytes': sum(seen.values())}
    if role is not None:
        spec = roles[role]
        rects = spec.get('rects')
        xywh = None
        if frame is not None or (texel is not None and rects is not None):
            require(rects, 'This role has no frame rectangles')
            index = integer(0 if frame is None else frame, 'frame', 0, len(rects) - 1)
            rect = rects[index]
            xywh = rect['xywh']
            result['frame'] = {'index': index, **rect}
            timeline = spec.get('timeline') or {}
            times = timeline.get('sample_times_s')
            if times is not None:
                result['frame']['time_s'] = times[index]
            elif 'frame_interval_s' in timeline:
                result['frame']['time_s'] = index * timeline['frame_interval_s']
        if texel is not None:
            require(spec['format'] == 'PNG', 'Texel sampling requires a PNG role')
            ox, oy, w, h = xywh or [0, 0, *spec['size_px']]
            x = integer(texel[0], 'texel x', 0, w - 1)
            y = integer(texel[1], 'texel y', 0, h - 1)
            result['texel'] = {'local_xy_px': [x, y], **_sample(tracked_file(spec['file']), spec, ox + x, oy + y)}
        if clip is not None:
            matches = [c for c in spec.get('clips', [])
                       if (c['selector'] == clip if clip.startswith('#') else c['name'] == clip)]
            require(len(matches) == 1, 'Unknown or ambiguous clip; use #index')
            result['clip'] = matches[0]
    return result
