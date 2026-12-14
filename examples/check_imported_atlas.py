"""Compare a consumer's top-left row-major RGBA8 readback to a verified AMT atlas."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
from amt.authoring import AssetBundle
from amt.common import require


def compare(directory, asset, role, frame, raw, width, height):
    bundle = AssetBundle(directory)
    contract = bundle.contract(asset, role=role, frame=frame)
    spec = contract['roles'][role]
    require(spec['bits_per_channel'] == 8 and spec['stored_channels'] == list('RGBA'),
            'Select an 8-bit RGBA atlas role')
    require([width, height] == spec['size_px'], 'Imported atlas dimensions differ')
    path = Path(raw)
    require(path.stat().st_size == width * height * 4, 'Expected one RGBA8 base level')
    with Image.open(bundle.file(asset,spec['file'])) as source:
        expected = source.tobytes()
    actual = path.read_bytes()
    x,y,w,h = contract['frame']['xywh']
    def tile(data):
        return b''.join(data[4*(row*width+x):4*(row*width+x+w)] for row in range(y,y+h))
    return dict(asset=asset, role=role, source_file=spec['file'], source_sha256=spec['sha256'],
                expected_rgba_sha256=hashlib.sha256(expected).hexdigest(),
                imported_rgba_sha256=hashlib.sha256(actual).hexdigest(),
                rgba_equal=actual==expected, frame=frame, xywh=[x,y,w,h],
                frame_equal=tile(expected)==tile(actual), expected_alpha=spec.get('alpha'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('directory','asset','role','raw'):
        parser.add_argument(key)
    parser.add_argument('--size', type=int, nargs=2, required=True, metavar=('WIDTH','HEIGHT'))
    parser.add_argument('--frame', type=int, default=0)
    args = parser.parse_args()
    result = compare(args.directory,args.asset,args.role,args.frame,args.raw,*args.size)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['rgba_equal'] else 1)
