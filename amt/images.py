"""Offline sprite and VFX authoring: PNGs and explicit atlas metadata only."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from .common import Recipe, fields, integer, number, require, sha

def atlas(frames, padding, columns):
    w, h = frames[0].size
    require(all((im.size == (w, h) for im in frames)), 'Frames must have identical dimensions')
    rows = (len(frames) + columns - 1) // columns
    aw = (w + padding * 2) * columns
    ah = (h + padding * 2) * rows
    require(aw <= 8192 and ah <= 8192, 'Atlas exceeds 8192px')
    out = Image.new('RGBA', (aw, ah))
    rects = []
    for i, im in enumerate(frames):
        x = i % columns * (w + padding * 2) + padding
        y = i // columns * (h + padding * 2) + padding
        pixels = np.asarray(im.convert('RGBA'))
        padded = np.pad(pixels, ((padding, padding), (padding, padding), (0, 0)), mode='edge')
        out.paste(Image.fromarray(padded), (x - padding, y - padding))
        rects.append({'index': i, 'xywh': [x, y, w, h], 'uv_top_left': [x / aw, y / ah, (x + w) / aw, (y + h) / ah]})
    return (out, rects)

def make_frame(kind, size, t, rng):
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    if kind == 'spark':
        alpha = np.exp(-((x / (0.025 + 0.015 * t)) ** 2 + (y / (0.45 + 0.2 * t)) ** 2) * 2) * np.sin(np.pi * t) ** 0.5
        rgb = np.empty((size, size, 3))
        rgb[:] = [1, 0.74, 0.3]
        rgb = np.clip(rgb + alpha[:, :, None] * 0.5, 0, 1)
    elif kind == 'ring':
        radius = 0.12 + 0.76 * t
        d = np.hypot(x, y)
        alpha = np.exp(-((d - radius) / (0.055 + 0.025 * t)) ** 2) * (1 - t) ** 0.65
        rgb = np.empty((size, size, 3))
        rgb[:] = [0.82, 0.91, 1]
    else:
        base = np.zeros((size, size))
        for scale, amp in ((0.09, 0.55), (0.035, 0.3), (0.012, 0.15)):
            noise = gaussian_filter(rng.normal(size=(size, size)), size * scale, mode='wrap')
            noise /= max(noise.std(), 1e-06)
            base += amp * noise
        shift = int(t * size * 0.14)
        noise = np.roll(base, -shift, axis=0)
        radius = 0.25 + 0.56 * t
        d = np.sqrt((x / (1 + 0.18 * t)) ** 2 + ((y + 0.14 * t) / (1 + 0.12 * t)) ** 2)
        shape = np.clip((radius - d + 0.16 * noise) / (0.14 + 0.15 * t), 0, 1)
        fade = np.sin(np.pi * t) ** 0.7
        alpha = shape * fade * np.clip(0.7 + 0.24 * noise, 0, 1)
        if kind == 'smoke':
            shade = np.clip(0.37 + 0.17 * noise + 0.15 * -y, 0.13, 0.77)
            rgb = np.repeat(shade[:, :, None], 3, axis=2)
        else:
            width = np.clip(0.56 * (y + 1) / 2 + 0.14, 0.12, 0.7)
            flame = np.clip((1 - np.abs(x) / width) * 1.5, 0, 1) * np.clip((0.83 - np.abs(y + 0.08)) / 0.28, 0, 1)
            alpha *= flame
            heat = np.clip(shape * 0.65 + noise * 0.24 + 0.25 * (y + 1), 0, 1)
            rgb = np.stack([np.ones_like(heat), 0.12 + 0.85 * heat, 0.025 + 0.75 * heat ** 3], axis=-1)
    edge = np.clip((1 - np.maximum(np.abs(x), np.abs(y))) * 12, 0, 1)
    alpha *= edge
    return Image.fromarray(np.uint8(np.clip(np.dstack((rgb, alpha)), 0, 1) * 255), 'RGBA')

def flipbook(ctx, p):
    fields(p, ('kind', 'size', 'frames', 'columns', 'padding', 'fps', 'seed', 'sources', 'license', 'loop'), ())
    size = integer(p.get('size', 128), 'size', 16, 512)
    columns = integer(p.get('columns', 4), 'columns', 1, 32)
    pad = integer(p.get('padding', 2), 'padding', 1, 16)
    fps = number(p.get('fps', 20), 'fps', 1, 120)
    sources = p.get('sources')
    provenance = {}
    if sources is not None:
        require(isinstance(sources, list) and 2 <= len(sources) <= 128, '2..128 source frames')
        require(isinstance(p.get('license'), str) and p['license'].strip(), 'Source license required')
        frames = []
        provenance = {'license': p['license'], 'sources': []}
        for s in sources:
            path = ctx.input(s)
            provenance['sources'].append({'file': s, 'sha256': sha(path)})
            with Image.open(path) as im:
                frames.append(im.convert('RGBA').resize((size, size), Image.Resampling.LANCZOS))
        loop = p.get('loop', False)
        require(isinstance(loop, bool), 'loop must be boolean')
    else:
        kind = p.get('kind', 'smoke')
        require(kind in ('smoke', 'fire', 'spark', 'ring'), 'Unknown effect')
        n = integer(p.get('frames', 16), 'frames', 2, 128)
        seed = integer(p.get('seed', 0), 'seed', 0, 2 ** 32 - 1)
        require(not p.get('loop', False), 'Designed effects are one-shot; supply authored looping frames instead')
        frames = [make_frame(kind, size, i / (n - 1), np.random.default_rng(seed)) for i in range(n)]
        loop = False
        provenance = {'method': 'designed procedural effect; artistic review needed', 'seed': seed, 'kind': kind}
    out, rect = atlas(frames, pad, columns)
    out.save(ctx.output / 'atlas.png', optimize=True)
    return {'type': 'flipbook', 'file': 'atlas.png', 'frames': rect, 'size': list(out.size), 'fps': fps, 'loop': loop, 'alpha': 'straight', 'color_space': 'sRGB', 'provenance': provenance}

def sprite(ctx, p):
    fields(p, ('source', 'size', 'margin', 'license', 'trim', 'pivot'), ('source', 'license'))
    path = ctx.input(p['source'])
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    size = integer(p.get('size', 256), 'size', 16, 4096)
    margin = integer(p.get('margin', min(8, size // 3)), 'margin', 0, size // 3)
    with Image.open(path) as im:
        im = im.convert('RGBA')
        original = list(im.size)
        bbox = im.getchannel('A').getbbox()
        require(bbox is not None, 'Fully transparent sprite')
        trim = p.get('trim', True)
        require(type(trim) is bool, 'trim must be boolean')
        im = im.crop(bbox) if trim else im
        crop = bbox if trim else (0, 0, *original)
        old = im.size
        im.thumbnail((size - 2 * margin, size - 2 * margin), Image.Resampling.LANCZOS)
        x = (size - im.width) // 2
        y = (size - im.height) // 2
        out = Image.new('RGBA', (size, size))
        out.paste(im, (x, y))
        out.save(ctx.output / 'sprite.png', optimize=True)
    pivot = p.get('pivot', [original[0] / 2, original[1] / 2])
    require(isinstance(pivot, list) and len(pivot) == 2, 'pivot must be source XY pixels')
    px = x + (number(pivot[0], 'pivot') - crop[0]) * im.width / old[0]
    py = y + (number(pivot[1], 'pivot') - crop[1]) * im.height / old[1]
    return {'type': 'sprite', 'file': 'sprite.png', 'size': [size, size], 'pivot_pixels': [px, py], 'source_size': original, 'crop_xyxy': list(crop), 'provenance': {'license': p['license'], 'file': p['source'], 'sha256': sha(path)}}
RECIPES = [Recipe('vfx.flipbook', 'Authored RGBA frame atlas or designed smoke/fire/spark/ring one-shot; no particle runtime.', {'kind': 'smoke/fire/spark/ring', 'frames': '2..128', 'size': '16..512', 'columns': '1..32', 'padding': '1..16', 'fps': '1..120', 'sources': 'optional local images', 'license': 'required for sources', 'loop': 'authored only', 'seed': 'integer'}, flipbook), Recipe('image.sprite', 'Trim and fit authored RGBA image with source-relative pivot.', {'source': 'path', 'license': 'required', 'size': '16..4096', 'margin': 'pixels', 'trim': 'boolean', 'pivot': 'source XY pixels'}, sprite)]

def sprite_atlas(ctx, p):
    fields(p, ('sources', 'license', 'tile_size', 'columns', 'padding'), ('sources', 'license'))
    require(isinstance(p['license'], str) and p['license'].strip(), 'Source license required')
    sources = p['sources']
    require(isinstance(sources, dict) and 1 <= len(sources) <= 128, 'Named source map required, 1..128 sprites')
    size = integer(p.get('tile_size', 128), 'tile_size', 16, 512)
    columns = integer(p.get('columns', 4), 'columns', 1, 32)
    pad = integer(p.get('padding', 2), 'padding', 1, 16)
    frames = []
    meta = []
    from .common import ident
    for name, file in sources.items():
        ident(name)
        path = ctx.input(file)
        with Image.open(path) as im:
            im = im.convert('RGBA')
            original = list(im.size)
            im.thumbnail((size, size), Image.Resampling.LANCZOS)
            tile = Image.new('RGBA', (size, size))
            x = (size - im.width) // 2
            y = (size - im.height) // 2
            tile.paste(im, (x, y))
            frames.append(tile)
        meta.append({'name': name, 'source': file, 'sha256': sha(path), 'source_size': original, 'content_xywh_in_tile': [x, y, im.width, im.height]})
    out, rect = atlas(frames, pad, columns)
    out.save(ctx.output / 'atlas.png', optimize=True)
    return {'type': 'sprite_atlas', 'file': 'atlas.png', 'size': list(out.size), 'sprites': [{**a, **b} for a, b in zip(rect, meta)], 'alpha': 'straight', 'color_space': 'sRGB', 'provenance': {'license': p['license']}}
RECIPES.append(Recipe('image.atlas', 'Pack named authored sprites into padded RGBA atlas.', {'sources': 'name -> local image path', 'license': 'required', 'tile_size': '16..512', 'columns': '1..32', 'padding': '1..16'}, sprite_atlas))
