import struct,zlib,tempfile,unittest
from amt.quality_metrics import file_metrics
from amt.common import AssetError
from amt.images import sprite
from amt.preflight_checks import _analyze
from PIL import Image
from pathlib import Path
from amt.asset_optimize import texture
from amt.common import Context
def chunk(t,b):
 return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
def fixture(p):
 size=32
 row=b''.join(struct.pack('>HHH',1024+i,32768+i,54000+i) for i in range(size))
 p.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,16,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+row)*size,0))+chunk(b'IEND',b''))

class MaintenanceRegression(unittest.TestCase):
    def test_native_precision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            fixture(root/'source.png')
            out=root/'out'
            out.mkdir()
            ctx=Context(root,out,{})
            params=dict(source='source.png',license='test')
            texture(ctx,params)
            self.assertEqual((out/'texture.png').read_bytes(),(root/'source.png').read_bytes())
            self.assertEqual(file_metrics(root/'source.png')['uncompressed_sample_bytes'],32*32*6)
            with self.assertRaises(AssetError):
                texture(ctx,dict(params,max_size=16))

    def test_sprite_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            Image.new('RGBA',(8,8),'white').save(root/'source.png')
            ctx=Context(root,root,{})
            p=dict(source='source.png',size=16,license='test')
            self.assertEqual(sprite(ctx,p)['size'],[16,16])
            with self.assertRaises(AssetError):
                sprite(ctx,dict(p,trim='false'))

    def test_field_collision(self):
        field=dict(kind='constant',value=0)
        issues,_=_analyze('material.compose',dict(tile_m=1,base={},fields={'Grain':field,'grain':field}))
        self.assertIn('invalid_field_names',[i['code'] for i in issues])
