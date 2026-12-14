"""Surface binding, UV and appearance regression checks."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from amt.common import AssetError, json_write
from amt.composition import audit_composition, expand_parts
from amt.geometry import Mesh
from amt.glb import read
from amt.project import build
from amt.quality import audit
from amt.surface_layout import _charts, _select_regions, _tangent


def _assets():
    tex={'id':'coat','kind':'material.compose','params':{
        'tile_m':.25,'size':96,'base':{'surface':{'color':[.26,.39,.45]}},
        'fields':{'grain':{'kind':'noise','scale_m':.016}},
        'layers':[{'mask':'grain','surface':{'height_mm':1}}]}}
    defs={'plate':{'geometry':{'shape':'box','size':[.5,.1,.25]},'material':{
        'source':'coat','name':'Original','normal_strength':.7,'require_maps':['normal']},
        'uv':{'*':{'mode':'box'}},
        'regions':[{'slot':'upper','normal':{'axis':[0,1,0],'angle_deg':1}}]}}
    origin={'name':'panel','definition':'plate','repeat':{'mode':'linear','count':3,'step':[.6,0,0],
        'finishes':[{}, {'slots':{'upper':{'source':'coat','color':[.5,1,1,1]}}}]}}
    separation={'kind':'material_distinct','a':['panel','upper'],'b':['panel_1','upper']}
    assembly={'id':'assembly','kind':'model.compose','depends':['coat'],'params':{
        'definitions':defs,'parts':[origin],'checks':[separation]}}
    lod=deepcopy(assembly)
    lod.update(id='proxy',depends=['coat','assembly'])
    lod['params']['definitions']['plate']['geometry']['size'][0]=.49
    lod['params']['checks'].append({'kind':'material_matches','a':['panel','upper'],'b':['panel','upper'],
                                   'reference':'assembly'})
    optimized={'id':'small','kind':'model.optimize','depends':['proxy'],
               'params':{'asset':'proxy','max_texture_size':32}}
    return [tex,assembly,lod,optimized]


class GeometryMaterials(unittest.TestCase):
    def test_variants_share_geometry_and_survive_optimization(self):
        with TemporaryDirectory() as td:
            out=Path(td)
            req=out/'recipe.json'
            json_write(req,{'schema':1,'assets':_assets()})
            result=build(req,out/'art')
            self.assertEqual(audit(out/'art')['summary'],{'pass':4,'review':0,'error':0})
            original=result['assets'][1]['metadata']['composition']
            derived=result['assets'][3]['metadata']['composition']
            a=original['parts']['panel']['material_surfaces']['upper']
            b=original['parts']['panel_1']['material_surfaces']['upper']
            c=derived['parts']['panel']['material_surfaces']['upper']
            self.assertEqual(a['geometry_sha256'],b['geometry_sha256'])
            self.assertEqual(a['source'],b['source'])
            self.assertNotEqual(a['appearance'],b['appearance'])
            self.assertTrue(a['tangents'])
            self.assertAlmostEqual(a['uv']['texels_per_m'],384.)
            self.assertEqual(c['source'],a['source'])
            self.assertEqual(c['maps']['normal']['size'],[32,32])
            self.assertEqual(c['resized_maps']['normal'][0]['before_sha256'],a['maps']['normal']['sha256'])
            self.assertAlmostEqual(c['uv']['texels_per_m'],128.,places=4)
            d,_=read(out/'art/assets/assembly/model.glb')
            meshes=[d['nodes'][original['parts'][k]['node']]['mesh'] for k in ('panel','panel_1','panel_2')]
            self.assertEqual(meshes[0],meshes[2])
            self.assertNotEqual(meshes[0],meshes[1])
            def top(mesh):
                return next(x for x in d['meshes'][mesh]['primitives'] if x['extras']['amt_slot']=='upper')
            self.assertEqual(top(meshes[0])['attributes'],top(meshes[1])['attributes'])
            self.assertEqual(top(meshes[0])['indices'],top(meshes[1])['indices'])
            self.assertNotEqual(top(meshes[0])['material'],top(meshes[1])['material'])
            tampered=deepcopy(original)
            tampered['parts']['panel']['material_surfaces']['upper']['maps']['normal']['sha256']='0'*64
            with self.assertRaisesRegex(AssetError,'Embedded image changed'):
                audit_composition(out/'art/assets/assembly/model.glb',tampered)

    def test_requires_maps_and_detects_collapsed_visual_variation(self):
        for edit,message in (
            (lambda p:p['definitions']['plate']['material']['require_maps'].append('emission'),'Required material maps missing'),
            (lambda p:p['parts'][0]['repeat'].update(finishes=[{},{}]),'identical exported appearance'),
            (lambda p:p['definitions']['plate']['uv'].update(upper={'mode':'planar','axes':'xy'}),'degenerate UV'),
        ):
            with self.subTest(message=message), TemporaryDirectory() as td:
                p=Path(td)
                assets=_assets()[:2]
                edit(assets[1]['params'])
                json_write(p/'recipe.json',{'schema':1,'assets':assets})
                with self.assertRaisesRegex(AssetError,message):
                    build(p/'recipe.json',p/'output')

    def test_reference_material_assertion_fails_on_inadvertent_lod_edit(self):
        with TemporaryDirectory() as td:
            p=Path(td)
            assets=_assets()[:3]
            assets[2]['params']['definitions']['plate']['material']['color']=[.7,1,1,1]
            json_write(p/'recipe.json',{'schema':1,'assets':assets})
            with self.assertRaisesRegex(AssetError,'differs from assembly'):
                build(p/'recipe.json',p/'out')

    def test_metric_projection_and_mirrored_tangent(self):
        points=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        n=np.tile([0.,0,1],(3,1))
        mesh=Mesh(points,n,points[:,:2],np.array([[0,1,2]]))
        chart=_charts(mesh,[True],{'mode':'planar','axes':'xy','scale':[-1,1]},.25)
        np.testing.assert_array_equal(chart.uv,np.array([[0.,0],[-4,0],[0,4]]))
        _,tangent=_tangent(chart)
        np.testing.assert_allclose(tangent,np.tile([-1,0,0,-1],(3,1)))

    def test_painted_mask_uses_original_uv_and_has_provenance(self):
        points=np.array([[0.,0,0],[1,0,0],[0,1,0],[1,1,0]])
        mesh=Mesh(points,np.tile([0.,0,1],(4,1)),points[:,:2],np.array([[0,1,2],[1,3,2]]))
        with TemporaryDirectory() as td:
            file=Path(td)/'mask.png'
            Image.fromarray(np.uint8([[255,0],[0,0]])).save(file)
            class Inputs:
                def input(self,name):
                    return file
            labels,records=_select_regions(Inputs(),mesh,np.full(2,'body',dtype=object),[
                {'slot':'painted','mask':{'file':'mask.png','license':'original test'},
                 'normal':{'axis':[0,0,1],'angle_deg':5}}])
            np.testing.assert_array_equal(labels,['painted','body'])
            self.assertEqual(len(records[0]['mask_sha256']),64)

    def test_repeat_finish_order_with_stationary_uv(self):
        pattern={'name':'pin','definition':'pin','repeat':{'mode':'linear','count':4,'step':[.18,0,0],
            'finishes':[{}, {'slots':{'top':'steel'}}]},'slots':{'top':'paint','side':'rubber'}}
        expanded=expand_parts([pattern])
        self.assertEqual([x['slots']['top'] for x,_ in expanded.values()],['paint','steel','paint','steel'])
        self.assertTrue(all(x['slots']['side']=='rubber' for x,_ in expanded.values()))


if __name__=='__main__':
    unittest.main()
