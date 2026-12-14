import json, shutil, subprocess
import pytest
import numpy as np
from amt import runtime, geometry, layout, foley, particles, fracture, reactions, volume
from amt.events import Curve, Timeline, EventStream, Event
from amt.integration import verify_bridge
from amt.common import AssetError


@pytest.fixture
def runtime_data(tmp_path):
    m = geometry.box([1] * 3)
    piece, _, _ = fracture.split(m, [0] * 3, [1, 0, 0])
    g = fracture.Support({0: [0] * 3, 1: [1] * 3}, [(0, 1, 0.4)], [0])
    g.load(0.5)
    v = volume.Volume(-1, 0.1)
    v.edit([0] * 3, 0.2)
    zone = layout.Box((0, 0, 0), (6, 3, 4))
    item = layout.attach(zone, (0.8, 0.4, 0.1), "inner_left")
    p = particles.ParticleSet([[0, 1, 0], [1, 1, 0]], lifetime=[0.1, 0.5])
    frames = [p.snapshot()]
    particles.advance(p, 0.2)
    frames.append(p.snapshot())
    cache = tmp_path / "cache"
    reactions.export(
        cache,
        frames,
        EventStream([Event(0.1)]),
        Timeline(0.5),
        {"t": Curve([[0, 0], [1, 2]])},
    )
    data = runtime.read_cache(cache)
    assert np.array_equal(runtime.particles(frames)["offsets"], [0, 2, 3])
    data.update(
        sound=foley.contact("wood", "concrete"),
        zone=zone,
        item=item,
        part=piece,
        graph=g,
        terrain=v,
        mask=v.field((0, 0, 0), "damage"),
    )
    return data


def test_full_handoff(tmp_path, runtime_data):
    data = runtime_data
    dest = tmp_path / "out"
    runtime.export(dest, data, "webgpu")
    assert verify_bridge(dest)["valid"]
    if shutil.which("node"):
        subprocess.run(
            [
                "node",
                "--input-type=module",
                "-e",
                """
import * as a from './amt_bridge.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const manifest=JSON.parse(fs.readFileSync('bridge.json'));
const buf=fs.readFileSync('runtime.bin');
const d=a.decodeRuntime(manifest,buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length));
assert.deepEqual(a.attach(d.zone,[.8,.4,.1],'inner_left'),d.item);
assert.equal(a.particleFrame(d.particles,0).count,2);
assert.deepEqual([...a.particleFrame(d.particles,1).position],[1,1,0]);
assert.equal(a.sampleTrack(d.timeline.tracks.t,.25),.5);
assert.equal(a.eventsBetween(d.events,0,.1).length,0);
assert.equal(a.eventsBetween(d.events,.1,.2).length,1);
assert.ok(a.mixLayers(d.sound).some(x=>Math.abs(x)>0));
assert.ok(d.part.mesh.triangles.values.length>0);
assert.equal(a.supportGroups(d.graph).filter(g=>!g.supported).length,1);
d.graph.damage.values[0]=0;
assert.equal(a.loadBonds(d.graph,1).broken.length,1);
assert.equal(a.loadBonds(d.graph,1).broken.length,0);
assert.deepEqual(a.localToWorld(d.item,[0,0,0]),d.item.low.map((v,i)=>(v+d.item.high[i])/2));
assert.ok(d.terrain.indices.shape[0]>0 && d.mask.values.shape.length===3);
assert.equal(a.accumulateDamage(.5,.5).broken,true);
assert.equal(a.namedRandom(42,'x')(),a.namedRandom(42,'x')());
let x=a.attach(d.zone,[1,1,1],'floor',{uv:[0,0]}),y=a.attach(d.zone,[1,1,1],'floor',{uv:[1,1]});
assert.equal(a.chooseLayout({a:()=>[x,y],b:()=>[x]}).scene.a,y);
const fake={createBuffer:({size})=>({buffer:new ArrayBuffer(size),getMappedRange(){return this.buffer},unmap(){}})};
assert.deepEqual([...new Float32Array(a.uploadChannelGPU(fake,d.particles.position,1).buffer)],[...d.particles.position.values]);
assert.throws(()=>a.decodeRuntime(manifest,new ArrayBuffer(4)));
""",
            ],
            check=True,
            cwd=dest,
        )
    (dest / "runtime.bin").write_bytes(b"bad")
    with pytest.raises(AssetError):
        verify_bridge(dest)


def test_rejected(tmp_path):
    with pytest.raises(AssetError):
        runtime.export(tmp_path / "bad", {"bad": np.array([np.nan])})
    assert not (tmp_path / "bad").exists()


def test_godot_reader(tmp_path, runtime_data):
    from pathlib import Path
    data = runtime_data
    data.update(unsigned=np.array([2**32-1]), signed=np.array([-21]),
                empty=np.empty((2,0)), scalar=np.array(2.5))
    dest=tmp_path/'game'
    runtime.export(dest,data,'godot')
    assert verify_bridge(dest)['valid']
    runtime.export(dest/'tree',{'ok':True},'godot')
    if not shutil.which("godot"):
        pytest.skip("Godot executable unavailable")
    (dest/'project.godot').write_text('config_version=5\n')
    shutil.copy(Path(__file__).with_name('check_runtime.gd'),dest)
    result=subprocess.run(['godot','--headless','--quit-after','3','-s','check_runtime.gd'],
                          cwd=dest,capture_output=True,text=True,timeout=25)
    log=result.stdout+result.stderr
    assert result.returncode==0 and 'AMT_GODOT_OK' in log and 'ERROR:' not in log, log
