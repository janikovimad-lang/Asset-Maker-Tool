"""Offline visual contact sheets for image assets, separated from publishable files."""
from pathlib import Path
from PIL import Image, ImageDraw
from .common import json_read, require, safe_relative
from .project import verify

def review(root, out, *, ids=None):
    root = Path(root).resolve()
    out = Path(out).resolve()
    require(not out.exists() and (not out.is_relative_to(root)), 'Choose a fresh review directory outside asset build')
    verify(root)
    manifest = json_read(root / 'manifest.json')
    out.mkdir(parents=True)
    count = 0
    for a in manifest['assets']:
        if ids is not None and a['id'] not in ids: continue
        m = a['metadata']
        base = root / 'assets' / a['id']
        tiles = []
        if m['type'] == 'material':
            for name, path in m['maps'].items():
                with Image.open(safe_relative(base, path)) as im:
                    tiles.append((name, im.convert('RGBA')))
            if 'height' in m:
                import numpy as np
                with Image.open(safe_relative(base, m['height']['file'])) as im:
                    gray = Image.fromarray(np.uint8(np.asarray(im,dtype=np.float32)/65535*255+.5))
                    tiles.append(('height 16-bit', gray.convert('RGBA')))
            for i, path in enumerate(m.get('masks', []), 1):
                with Image.open(safe_relative(base, path)) as im:
                    tiles.append((f'layer mask {i}', im.convert('RGBA')))
        elif m['type'] in ('flipbook', 'sprite_atlas'):
            with Image.open(safe_relative(base, m['file'])) as im:
                for frame in m.get('frames', m.get('sprites', [])):
                    x, y, w, h = frame['xywh']
                    tiles.append((str(frame.get('name', frame.get('index', len(tiles)))), im.crop((x, y, x + w, y + h)).convert('RGBA')))
        elif m['type'] in ('sprite', 'texture'):
            with Image.open(safe_relative(base, m['file'])) as im:
                tiles.append(('sprite', im.convert('RGBA')))
        if not tiles:
            continue
        columns = min(6, len(tiles))
        rows = (len(tiles) + columns - 1) // columns
        sheet = Image.new('RGB', (columns * 180, rows * 204), (27, 31, 36))
        d = ImageDraw.Draw(sheet)
        for i, (name, im) in enumerate(tiles):
            im.thumbnail((160, 160))
            x = i % columns * 180 + 10
            y = i // columns * 204 + 10
            d.rectangle((x, y, x + 159, y + 159), fill=(45, 50, 56))
            sheet.paste(im, (x + (160 - im.width) // 2, y + (160 - im.height) // 2), im)
            d.text((x, y + 168), name, fill='white')
        sheet.save(out / (a['id'] + '.png'))
        count += 1
    return {'sheets': count, 'directory': str(out), 'limitations': 'Image review only. Model rendering and listening must be done with an external viewer/player.'}
