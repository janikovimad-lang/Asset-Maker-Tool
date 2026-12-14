"""PBR media intake and explicitly stylized procedural material authoring."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .common import Recipe, require, fields, integer, number, vec, sha

def img(path, mode, size):
    with Image.open(path) as im:
        require(abs(im.width / im.height - size[0] / size[1]) < max(0.015, 1 / min(size)), 'PBR maps must share an aspect ratio')
        return im.convert(mode).resize(size, Image.Resampling.LANCZOS)

def renormalize_normal(im):
    a = np.asarray(im, dtype=np.float32) / 127.5 - 1
    length = np.linalg.norm(a, axis=-1, keepdims=True)
    a = np.where(length > 1e-05, a / np.maximum(length, 1e-05), np.array([0, 0, 1]))
    return Image.fromarray(np.uint8(np.clip((a + 1) * 127.5 + 0.5, 0, 255)))

def save(im, path):
    im.save(path, optimize=True)

def normal_from_height(height, strength):
    a = np.asarray(height, dtype=np.float32) / 255.0
    dx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * 0.5 * strength
    dy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * 0.5 * strength
    n = np.stack((-dx, dy, np.ones_like(a)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(np.uint8(np.clip((n * 0.5 + 0.5) * 255, 0, 255)))

def maps(ctx, base, rough, metal, ao, normal, alpha='OPAQUE', cutoff=0.5):
    save(base, ctx.output / 'basecolor.png')
    save(Image.merge('RGB', (ao, rough, metal)), ctx.output / 'orm.png')
    files = {'basecolor': 'basecolor.png', 'orm': 'orm.png'}
    if normal is not None:
        save(normal, ctx.output / 'normal.png')
        files['normal'] = 'normal.png'
    return {'type': 'material', 'maps': files, 'color_space': {'basecolor': 'sRGB', 'orm': 'linear', 'normal': 'linear OpenGL +Y'}, 'orm_channels': {'R': 'ambient_occlusion', 'G': 'roughness', 'B': 'metallic'}, 'alpha_mode': alpha, 'alpha_cutoff': cutoff, 'size': list(base.size)}

def source(ctx, p):
    fields(p, ('basecolor', 'roughness', 'metallic', 'ao', 'normal', 'height', 'normal_strength', 'size', 'alpha_mode', 'alpha_cutoff', 'license', 'credit'), ('basecolor', 'roughness', 'metallic', 'license'))
    limit = integer(p.get('size', 512), 'size', 16, 4096)
    with Image.open(ctx.input(p['basecolor'])) as base_source:
        w, h = base_source.size
        factor = min(1, limit / max(w, h))
        size = (max(1, round(w * factor)), max(1, round(h * factor)))
    alpha = p.get('alpha_mode', 'OPAQUE')
    require(alpha in ('OPAQUE', 'MASK', 'BLEND'), 'Bad alpha_mode')
    require(p['license'].strip(), 'Source license required')
    sources = {}

    def load(key, mode):
        path = ctx.input(p[key])
        sources[key] = {'file': p[key], 'sha256': sha(path)}
        return img(path, mode, size)

    def scalar(key, default):
        if key in p and isinstance(p[key], str):
            return load(key, 'L')
        return Image.new('L', size, round(number(p.get(key, default), key, 0, 1) * 255))
    base = load('basecolor', 'RGB' if alpha == 'OPAQUE' else 'RGBA')
    require(not ('normal' in p and 'height' in p), 'Choose normal or height, not both')
    normal = renormalize_normal(load('normal', 'RGB')) if 'normal' in p else normal_from_height(load('height', 'L'), number(p.get('normal_strength', 4), 'normal_strength', 0, 100)) if 'height' in p else None
    result = maps(ctx, base, scalar('roughness', 0.6), scalar('metallic', 0), scalar('ao', 1), normal, alpha, number(p.get('alpha_cutoff', 0.5), 'alpha_cutoff', 0, 1))
    result['provenance'] = {'license': p['license'], 'credit': p.get('credit', ''), 'sources': sources}
    return result

def procedural(ctx, p):
    fields(p, ('size', 'seed', 'color', 'roughness', 'metallic', 'pattern', 'strength', 'roughness_variation', 'normal_strength'), ('color',))
    size = integer(p.get('size', 256), 'size', 16, 2048)
    seed = integer(p.get('seed', 0), 'seed', 0, 2 ** 32 - 1)
    color = np.array(vec(p['color'], 3, 'color', 0, 1))
    rough = number(p.get('roughness', 0.65), 'roughness', 0, 1)
    metal = number(p.get('metallic', 0), 'metallic', 0, 1)
    strength = number(p.get('strength', 0.18), 'strength', 0, 1)
    pattern = p.get('pattern', 'grain')
    require(pattern in ('grain', 'brushed', 'wood'), 'Unknown pattern')
    rng = np.random.default_rng(seed)
    noise = rng.normal(size=(size, size))
    smooth = gaussian_filter(noise, sigma=(1, 12) if pattern in ('brushed', 'wood') else 2, mode='wrap')
    smooth /= max(smooth.std(), 1e-06)
    if pattern == 'wood':
        y, x = np.mgrid[0:size, 0:size]
        smooth = 0.65 * np.sin(2 * np.pi * (y * 9 / size + 0.12 * smooth)) + 0.35 * smooth
    h = np.clip(0.5 + 0.13 * smooth, 0, 1)
    rgb = np.uint8(np.clip(color[None, None, :] * (1 + strength * smooth[:, :, None]), 0, 1) * 255)
    base = Image.fromarray(rgb)
    height = Image.fromarray(np.uint8(h * 255))
    r = Image.fromarray(np.uint8(np.clip(rough + number(p.get('roughness_variation', .06), 'roughness_variation', 0, 1) * smooth, 0, 1) * 255))
    out = maps(ctx, base, r, Image.new('L', (size, size), round(metal * 255)), Image.new('L', (size, size), 255), normal_from_height(height, number(p.get('normal_strength', 4), 'normal_strength', 0, 100)))
    out['provenance'] = {'method': 'designed procedural pattern, not measured PBR', 'seed': seed}
    return out
RECIPES = [Recipe('material.pbr', 'Prepare local authored PBR maps; pack ORM, preserve provenance.', {'basecolor': 'path', 'roughness': '0..1 or path', 'metallic': '0..1 or path', 'license': 'required source license', 'size': '16..4096', 'normal': 'optional OpenGL normal OR height', 'alpha_mode': 'OPAQUE/MASK/BLEND', 'ao': 'optional scalar/map'}, source), Recipe('material.procedural', 'Stylized tileable grain, brushed metal or wood-like surface.', {'color': 'sRGB RGB 0..1', 'pattern': 'grain/brushed/wood', 'size': '16..2048', 'seed': 'integer', 'roughness': '0..1', 'metallic': '0..1', 'strength': 'albedo contrast 0..1', 'roughness_variation':'0..1', 'normal_strength':'0..100'}, procedural)]
