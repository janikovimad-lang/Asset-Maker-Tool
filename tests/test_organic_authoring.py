"""Independent numerical/topological tests for general organic authoring."""
import copy,json
from pathlib import Path
import numpy as np
import pytest
from amt.common import AssetError, json_write
from amt.organic_geometry import Curve,Profile,sweep,ribbon,attach_frame,ridge_factor
from amt.project import build,verify
from amt.quality import audit
from amt.delivery import deliver,preflight
from amt.glb import read
from amt.character_assets import accessor
from amt.organic_authoring import audit_organic

ROOT=Path(__file__).resolve().parents[1]

def sample():return json.loads((ROOT/'examples/organic_catalog.json').read_text())
def request(tmp_path,data):p=tmp_path/'request.json';json_write(p,data);return p

def curve():return Curve([[0,0,0],[.12,.4,0],[-.1,.8,.05],[0,1.3,.12]],[1,0,0])

def profile():return Profile([[0,.05,.04],[.4,.08,.05],[1,.018,.02]],2,'profile')

def test_frames_orthonormal_and_continuous():
    c=curve();_,a,u,v=c.frame(np.linspace(0,1,1000));assert np.allclose(np.sum(a*u,axis=1),0,atol=1e-12);assert np.allclose(np.cross(u,v),a,atol=1e-12);assert np.allclose(np.linalg.norm(u,axis=1),1);assert (np.sum(u[1:]*u[:-1],axis=1)>.98).all()

def test_frames_independent_of_sample_order():
    c=curve();t=np.array([.2,.5,.75]);a=c.frame(t);b=c.frame(t[::-1]);assert all(np.allclose(x,y[::-1]) for x,y in zip(a,b))

def test_profile_no_overshoot():
    p=profile();a=p(np.linspace(0,1,500));assert np.all(a>0);assert np.all(a[:,0]<=.08+1e-12);assert np.allclose(p(.4),[.08,.05])

@pytest.mark.parametrize('steps,sides',[(8,8),(32,24),(64,48),(12,17)])
def test_sweep_closed_welded(steps,sides):
    m=sweep(curve(),profile(),steps,sides);assert len(m.triangles)==2*sides*(steps+1)
    q,inv=np.unique(m.positions.round(10),axis=0,return_inverse=True);f=inv[m.triangles];e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,cnt=np.unique(np.sort(e,axis=1),axis=0,return_counts=True);assert np.all(cnt==2)
    assert np.allclose(m.normals[:sides+1][0],m.normals[:sides+1][-1]);assert np.allclose(m.positions[0],m.positions[sides]);assert np.allclose(m.uv[0],[0,0]) and np.allclose(m.uv[sides],[1,0])
    assert len(q)-len(cnt)+len(f)==2

@pytest.mark.parametrize('twist',[-.2,0,.2])
def test_ridges_integral_and_bounded(twist):
    c=Curve([[0,0,0],[0,1,0]],[1,0,0]);p=Profile([[0,.1,.1],[1,.1,.1]],2,'p');m=sweep(c,p,64,96,(8,.2,twist,.15));pos=m.positions[:65*97].reshape(65,97,3);r=np.linalg.norm(pos[:,:,[0,2]],axis=-1);assert np.isclose(r[0].max(),.1);assert np.isclose(r[-1].max(),.1);assert np.allclose(r[32],.1*ridge_factor(np.arange(97)*2*np.pi/96,.5,(8,.2,twist,.15)));assert r[32].max()>.119; assert r.min()>=.1-1e-9;assert len(m.triangles)==2*96*65

def test_ribbon_campered_and_edge_wave():
    c=Curve([[0,0,0],[0,1,0]],[1,0,0]);p=Profile([[0,.03],[.5,.1],[1,.01]],1,'p');m=ribbon(c,p,32,8,.25,(.1,2));q=m.positions.reshape(33,9,3);assert np.isclose(q[16,4,2],-.025);assert np.isclose(q[16,0,0],-.1);assert len(m.triangles)==512

def test_attachment_ellipse_and_orientation():
    c=Curve([[0,0,0],[0,1,0]],[1,0,0]);p=Profile([[0,.1,.2],[1,.1,.2]],2,'p');a,R=attach_frame((c,p,None),.5,90,.5);assert np.allclose(a,[0,.5,-.1]);assert np.allclose(R.T@R,np.eye(3));assert np.isclose(np.linalg.det(R),1)

def test_attachment_respects_ridge():
    c=Curve([[0,0,0],[0,1,0]],[1,0,0]);p=Profile([[0,.1,.1],[1,.1,.1]],2,'p');a,_=attach_frame((c,p,(8,.2,0,.1)),.5,0,1);assert np.allclose(a,[.12,.5,0])

def test_build_lods_audit_materials_repeat(tmp_path):
    d=sample();p=request(tmp_path,d);m=build(p,tmp_path/'build')['assets'][0]['metadata'];a=m['organic_authoring'];assert len(a['parts'])==5;assert m['lods'][0]['triangles']>m['lods'][1]['triangles'];assert audit(tmp_path/'build')['summary']['error']==0;assert verify(tmp_path/'build')['assets']==1
    base=tmp_path/'build/assets/organic_sample';report=audit_organic(base,m);assert all(x['closed_sweeps']==1 for x in report['levels']);assert all(x['parts']==5 for x in report['levels']);assert all(a['parts'][f'blade_{j:03}']['attachment']['parent']=='stem' for j in range(4))
    for j in range(4):assert .85<=a['parts'][f'blade_{j:03}']['scale']<=1.15

def test_same_seed_reproducibility_and_different_seed(tmp_path):
    d=sample();p=request(tmp_path,d);a=build(p,tmp_path/'a')['assets'][0]['metadata'];b=build(p,tmp_path/'b')['assets'][0]['metadata'];assert a==b
    for n in ('model.glb','lod1.glb'):assert (tmp_path/'a/assets/organic_sample'/n).read_bytes()==(tmp_path/'b/assets/organic_sample'/n).read_bytes()
    d['assets'][0]['params']['seed']=99;p=request(tmp_path,d);c=build(p,tmp_path/'c')['assets'][0]['metadata'];assert a['organic_authoring']['parts']['stem']==c['organic_authoring']['parts']['stem'];assert a['organic_authoring']['parts']['blade_000']['scale']!=c['organic_authoring']['parts']['blade_000']['scale']

def test_lod0_unchanged_when_lods_added(tmp_path):
    d=sample();p=request(tmp_path,d);build(p,tmp_path/'a');d['assets'][0]['params']['lod_count']=0;p=request(tmp_path,d);build(p,tmp_path/'b');assert (tmp_path/'a/assets/organic_sample/model.glb').read_bytes()==(tmp_path/'b/assets/organic_sample/model.glb').read_bytes()

def test_nested_attachment(tmp_path):
    d=sample();parts=d['assets'][0]['params']['parts'];child=copy.deepcopy(parts[0]);child.update(name='branch',path=[[0,0,0],[.12,.15,0],[.22,.25,.02]],profile=[[0,.01,.012],[1,.003,.004]],frame_reference=[0,0,1],attach={'parent':'stem','t':.5});parts.insert(1,child);parts[-1]['attach']['parent']='branch';p=request(tmp_path,d);m=build(p,tmp_path/'out')['assets'][0]['metadata'];assert m['organic_authoring']['parts']['blade_000']['attachment']['parent']=='branch';assert audit(tmp_path/'out')['summary']['error']==0

def test_audit_catches_anchor_tamper(tmp_path):
    p=request(tmp_path,sample());meta=build(p,tmp_path/'out')['assets'][0]['metadata'];meta['organic_authoring']['parts']['blade_000']['start_authored_m'][0]+=1
    with pytest.raises(AssetError,match='anchor'):audit_organic(tmp_path/'out/assets/organic_sample',meta)

def test_declared_material_preflight(tmp_path):
    d=sample();d['assets'][0]['params']['parts'][1]['materials']=['missing'];assert not preflight(request(tmp_path,d))['ready']

@pytest.mark.parametrize('mutation',[
    lambda p:p.update(parts=[]),lambda p:p.update(seed=-1),lambda p:p.update(lod_count=3),
    lambda p:p['parts'][0].update(path=[[0,0,0],[0,0,0]]),lambda p:p['parts'][0].update(profile=[[0,0,.1],[1,.01,.01]]),
    lambda p:p['parts'][0].update(frame_reference=[0,1,0],path=[[0,0,0],[0,1,0]]),
    lambda p:p['parts'][0].update(ridges={'count':8,'depth':.2}),
    lambda p:p['parts'][1].update(edge_wave={'cycles':8,'amplitude':.2}),
    lambda p:p['parts'][1]['attach'].update(parent='future'),lambda p:p['parts'][1]['attach'].update(t=.4),
    lambda p:p['parts'][1]['repeat'].update(range=[.9,.2]),lambda p:p['parts'][1].update(material='steel'),
    lambda p:p['parts'][1].update(path=[[.1,0,0],[.4,.3,0]]),lambda p:p['parts'][1].update(name='stem'),
    lambda p:p['parts'][1].update(steps=256,across=32) or p['parts'][1]['repeat'].update(count=128),
])
def test_reject_invalid(tmp_path,mutation):
    d=sample();mutation(d['assets'][0]['params']);p=request(tmp_path,d)
    with pytest.raises((AssetError,ValueError)):build(p,tmp_path/'out')
    assert not (tmp_path/'out').exists()

def test_deliver_quality_and_selective_export(tmp_path):
    p=request(tmp_path,sample());r=deliver(p,tmp_path/'delivery',quality_report_enabled=True);assert r['audit']['error']==0
    report=json.loads((tmp_path/'delivery/quality/quality-report.json').read_text());a=report['assets'][0];assert set(a['previews'])=={'geometry','lod1'};assert all((tmp_path/'delivery/quality'/v).is_file() for v in a['previews'].values())
    import zipfile
    with zipfile.ZipFile(tmp_path/'delivery/assets.zip') as z:assert not any('quality/' in x for x in z.namelist());assert any('lod1.glb' in x for x in z.namelist())
