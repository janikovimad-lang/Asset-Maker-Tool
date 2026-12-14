import json
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import pytest
from amt.authoring import load_workflow
from amt.common import AssetError
from amt.components import compile_components
from amt.integration import plan_bridge, export_bridge, verify_bridge

EXAMPLES = Path(__file__).resolve().parents[1]/'examples'
WORKFLOW = json.loads((EXAMPLES/'components.json').read_text())
BINDINGS = json.loads((EXAMPLES/'bridge_bindings.json').read_text())


def test_nested_components_and_shared_input():
    p, ports = compile_components(EXAMPLES, WORKFLOW)
    compiled = p.compile().data
    assert compiled == load_workflow(EXAMPLES/'components.json').compile().data
    assert ports['body'] == 'small--body--mesh'
    assert ports['large_body'] == 'large--mesh'
    byid = {a['id']:a for a in compiled['assets']}
    assert byid[ports['body']]['depends'] == ['surface']
    assert byid[ports['large_body']]['depends'] == ['surface']
    assert byid[ports['body']]['params']['seed'] == 17
    assert byid[ports['large_body']]['params']['seed'] == 18
    assert len(byid) == 5
    assert p.preflight()['ready']


@pytest.mark.parametrize('bad', ['recursive','wrong_family','missing_port','unknown_ref','duplicate','wrong_type','forward_ref'])
def test_invalid_components(bad):
    w = deepcopy(WORKFLOW)
    if bad == 'recursive': w['components']['impact']['steps'][0]['use']='impact'
    elif bad == 'wrong_family': w['components']['rock']['inputs']['surface']='audio'
    elif bad == 'missing_port': w['steps'][1]['inputs']={}
    elif bad == 'unknown_ref': w['outputs']['body']={'$ref':'small.nothing'}
    elif bad == 'duplicate': w['steps'].append(deepcopy(w['steps'][1]))
    elif bad == 'wrong_type': w['steps'][1]['parameters']['seed']='17'
    elif bad == 'forward_ref': w['steps'][0],w['steps'][1]=w['steps'][1],w['steps'][0]
    with pytest.raises(AssetError): compile_components(EXAMPLES,w)


@pytest.fixture(scope='module')
def bundle(tmp_path_factory):
    output=tmp_path_factory.mktemp('components41')/'build'
    load_workflow(EXAMPLES/'components.json').build(output)
    return output


@pytest.mark.parametrize('target',['javascript','webgl','webgpu','godot'])
def test_bridge_targets(bundle,tmp_path,target):
    plan=plan_bridge(bundle,target,bindings=BINDINGS)
    assert plan['engine_verified'] is False
    assert plan['assets']['surface']['roles']['normal']['intent']['transfer']=='linear'
    assert plan['assets']['surface']['roles']['basecolor']['intent']['transfer']=='srgb'
    assert plan['assets']['sound']['roles']['take_1']['format']=='WAV'
    assert len(plan['payloads'])==7
    path=tmp_path/target
    export_bridge(bundle,path,target,bindings=BINDINGS)
    assert verify_bridge(path)=={'valid':True,'target':target,'assets':4,'files':7,'engine_verified':False}
    with pytest.raises(AssetError): export_bridge(bundle,path,target,bindings=BINDINGS)
    assert not (bundle/'bridge.json').exists()
    payload=path/next(iter(plan['payloads']))
    payload.write_bytes(payload.read_bytes()+b'x')
    with pytest.raises(AssetError): verify_bridge(path)


def test_bridge_selection_and_validation(bundle,tmp_path):
    with pytest.raises(AssetError): plan_bridge(bundle,'unity')
    with pytest.raises(AssetError): plan_bridge(bundle,'godot',ids=['surface'],bindings=BINDINGS)
    with pytest.raises(AssetError): plan_bridge(bundle,'godot',bindings={'bad':{'asset':'surface','roles':['unknown']}})
    with pytest.raises(AssetError): export_bridge(bundle,bundle/'inside','godot',ids=['surface'])
    plan=plan_bridge(bundle,'webgpu',bindings={'a':{'asset':'surface','roles':['basecolor']},'b':{'asset':'surface','roles':['basecolor']}})
    assert len(plan['payloads'])==1
    assert plan['assets']['a']['roles']['basecolor']['intent']['rgba8_format']=='rgba8unorm-srgb'


def test_js_consumer(bundle,tmp_path):
    node=shutil.which('node')
    if not node: pytest.skip('Node unavailable')
    path=tmp_path/'web'; export_bridge(bundle,path,'webgpu',bindings=BINDINGS)
    script=path/'test.mjs'
    script.write_text('''import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {role, roleURL, atlasFrame, atlasUV, decodeScalar, textureFormat, uploadWebGPU, uploadWebGL2} from './amt_bridge.mjs';
const m=JSON.parse(readFileSync(new URL('./bridge.json',import.meta.url)));
const spec=role(m,'smoke','beauty'); const t=spec.timeline;
assert.equal(atlasFrame(spec,0).index,0); assert.equal(atlasFrame(spec,t.duration_s).visible,false);
assert.equal(atlasFrame(spec,t.frame_interval_s*1.5).index,1);
assert.ok(Math.abs(atlasFrame(spec,t.frame_interval_s*1.5).mix-0.5)<1e-8);
const [x,y,w,h]=spec.rects[0].xywh, [aw,ah]=spec.size_px;
assert.deepEqual(atlasUV(spec,0,0,1),[(x+0.5)/aw,(y+h-0.5)/ah]);
assert.equal(readFileSync(roleURL(new URL('./bridge.json',import.meta.url),spec)).length,spec.bytes);
const periodic={rects:[{},{}],timeline:{mode:'periodic',sample_times_s:[0,0.3],period_s:1}};
assert.equal(atlasFrame(periodic,0.65).next,0); assert.ok(Math.abs(atlasFrame(periodic,0.65).mix-.5)<1e-8);
assert.equal(atlasFrame(periodic,1).index,0);
assert.equal(decodeScalar({offset:-2,scale:4},.75),1);
const color=role(m,'surface','basecolor');
assert.equal(textureFormat(color,'webgpu'),'rgba8unorm-srgb');
assert.equal(textureFormat(role(m,'surface','normal'),'webgl'),'RGBA8');
assert.throws(()=>textureFormat({...color,bits_per_channel:16},'webgpu'));
// Mock GPU validates the descriptor and upload, not a real GPU or shader.
const fake={createTexture(d){assert.equal(d.format,'rgba8unorm-srgb');return {destroy(){}}},queue:{writeTexture(dst,bytes,layout,size){assert.equal(bytes.length,size[0]*size[1]*4);assert.equal(layout.bytesPerRow,size[0]*4)}}};
uploadWebGPU(fake,color,new Uint8Array(color.size_px[0]*color.size_px[1]*4),6);
assert.throws(()=>uploadWebGPU(fake,color,new Uint8Array(1),6));
''')
    subprocess.run([node,str(script)],check=True)


def test_16_bit_contract_and_helper_hash(tmp_path):
    from amt.authoring import AuthoringProject
    p = AuthoringProject(EXAMPLES)
    p.add({'id':'surface','kind':'material.compose','params':{'size':64,'tile_m':0.5,
        'fields':{'grain':{'kind':'noise','scale_m':0.0625}},'base':{'surface':{
            'color':[0.2,0.34,0.45],'roughness':0.46,'height_mm':{'field':'grain','range':[-1,3]}}}}})
    bundle = tmp_path/'build'; p.build(bundle)
    target = tmp_path/'bridge'
    r = export_bridge(bundle,target,'webgpu',bindings={'relief':{'asset':'surface','roles':['height']}})
    spec=r['assets']['relief']['roles']['height']
    assert spec['bits_per_channel']==16 and spec['intent']['preserve_bits']==16
    assert spec['intent']['transfer']=='linear' and 'rgba8_format' not in spec['intent']
    assert spec['offset']<0 and spec['scale']>0
    assert (target/spec['path']).read_bytes()==(bundle/spec['path']).read_bytes()
    helper=target/r['helper']; helper.write_bytes(helper.read_bytes()+b'\n//changed')
    with pytest.raises(AssetError,match='Helper integrity'): verify_bridge(target)

def test_mixed_runtime_bridge(bundle,tmp_path):
    import numpy as np
    target=tmp_path/'combined'
    result=export_bridge(bundle,target,'webgl',bindings=BINDINGS,runtime={'mask':np.ones((2,2))})
    assert result['runtime']['bytes']==16
    assert verify_bridge(target)['files']==7
    assert (target/'amt_bridge.glsl').exists()


def test_godot_runtime_roles(bundle, tmp_path):
    import numpy as np
    out = tmp_path / "godot_runtime"
    report = export_bridge(bundle, out, "godot", bindings=BINDINGS,
                           runtime={"channel": np.array([1.5, 2.0])})
    assert report["runtime"]["bytes"] == 8 and report["helper"] == "amt_bridge.gd"
    assert verify_bridge(out)["assets"] == 4


def test_selected_roles_multiplatform(bundle, tmp_path, capsys):
    from amt.cli import main
    from amt import diagnostics as d
    out = tmp_path / "multiple"
    args = ["bridge", str(bundle), "--bindings", str(EXAMPLES/"bridge_bindings.json"),
            "--target","godot","--target","webgpu"]
    assert main(args)==0
    assert set(json.loads(capsys.readouterr().out))=={"godot","webgpu"}
    assert main(args+["--out", str(out)])==0
    assert verify_bridge(out)["targets"]==["godot","webgpu"]
    assert d.inspect(out)["status"]=="ok"
    assert d.validate("cli.bridge",dict(directory=str(bundle),target=["godot","webgpu"]))["ok"]
    assert not d.validate("integration.export_bridge",dict(directory=bundle,out=out,target=["godot","invalid"]))["ok"]
    (out/"godot/amt_bridge.gd").write_bytes(b"corrupt")
    assert d.inspect(out)["issues"]
    with pytest.raises(AssetError):
        verify_bridge(out)
    mixed = tmp_path / "mix"
    export_bridge(bundle,mixed,["javascript","webgl"],bindings=BINDINGS,runtime={"marker":1})
    assert verify_bridge(mixed)["valid"]
