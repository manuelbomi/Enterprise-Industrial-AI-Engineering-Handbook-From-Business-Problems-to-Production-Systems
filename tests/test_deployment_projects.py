"""CPU-first lab acceptance. Optional vendor runtimes do not imply cloud testing."""
from pathlib import Path
import numpy as np
import pytest
from projects.deployment.data import make_split,validate_matrix,metric_report,FEATURES,SCHEMA_ID
from projects.deployment.batching import Request,simulate
from projects.deployment.artifact import Activation,sign_bundle,verify_bundle,Release,canonical
from projects.deployment.serving import create_app,Principal

@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    pytest.importorskip("torch");pytest.importorskip("onnx");pytest.importorskip("onnxruntime")
    from projects.deployment.model import train,export
    m,t,_,_=train()
    p=tmp_path_factory.mktemp("deployment")/"model.onnx";export(m,p)
    return m,t,p

def test_split():
    ids=[set(make_split(split)[2]) for split in ("train","validation","calibration","test")]
    assert sum(map(len,ids))==len(set.union(*ids))

@pytest.mark.parametrize("bad",[np.zeros((1,4)),np.zeros((0,4),np.float32),
    np.zeros((65,4),np.float32),np.zeros((1,3),np.float32),
    np.array([[1,1,np.nan,.5]],np.float32),np.array([[351,50,2,.5]],np.float32)])
def test_contract(bad):
    with pytest.raises(ValueError):validate_matrix(bad)

def test_metrics():
    result=metric_report([1,0],[.1,.9],.5)
    assert result["false_negative"]==1 and result["false_positive"]==1 and result["illustrative_cost"]==110

def test_ort_parity(exported):
    from projects.deployment.model import predict
    from projects.deployment.runtimes import Ort,predict_batches
    m,t,p=exported;x,_,_=make_split("test")
    assert np.max(np.abs(predict(m,x)-predict_batches(Ort(str(p)),x)))<1e-5

def test_openvino_parity(exported):
    pytest.importorskip("openvino")
    from projects.deployment.model import predict
    from projects.deployment.runtimes import OpenVino,predict_batches
    m,t,p=exported;x,_,_=make_split("test")
    assert np.max(np.abs(predict(m,x)-predict_batches(OpenVino(p),x)))<1e-5

def test_quantization(exported,tmp_path):
    from shutil import copyfile
    from projects.deployment.model import predict
    from projects.deployment.runtimes import Ort,quantize,predict_batches
    m,t,p=exported;src=tmp_path/"raw.onnx";copyfile(p,src)
    d=tmp_path/"d.onnx";s=tmp_path/"s.onnx";quantize(src,d,s)
    x,_,_=make_split("test");ref=predict(m,x)
    for path in (d,s):
        q=predict_batches(Ort(str(path)),x)
        # Educational acceptance only: a real policy must assess decision cost,
        # subgroup error and critical misses, not just artifact or parity size.
        assert np.max(np.abs(q-ref))<.08
        assert len(q)==len(x) and path.stat().st_size<src.stat().st_size

@pytest.fixture(scope="module")
def signed(exported):
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    _,t,p=exported;blob=p.read_bytes();key=Ed25519PrivateKey.generate()
    manifest,sig=sign_bundle(blob,key,"lab",2,1000,t)
    return blob,manifest,sig,key

def verify(signed,**overrides):
    blob,m,sig,key=signed
    args={"scope":"lab","approved_version":2,"now":900};args.update(overrides)
    return verify_bundle(blob,m,sig,key.public_key(),**args)

def test_signed_bundle(signed):
    assert verify(signed).version==2

@pytest.mark.parametrize("changes",[{"scope":"other"},{"approved_version":1},{"now":1000}])
def test_release_rejection(signed,changes):
    with pytest.raises(ValueError):verify(signed,**changes)

def test_signature_and_digest(signed):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    blob,m,sig,key=signed
    with pytest.raises(InvalidSignature):verify((blob,m+b" ",sig,key))
    with pytest.raises(ValueError):verify((blob+b"x",m,sig,key))
    with pytest.raises(InvalidSignature):verify((blob,m,sig,Ed25519PrivateKey.generate()))

def test_activation_fencing(signed):
    a=Activation("lab");r=verify(signed)
    gen=a.activate(r,expected_generation=0,now=900)
    assert gen==1
    with pytest.raises(ValueError):a.activate(r,expected_generation=0,now=900)
    with pytest.raises(ValueError):a.snapshot(1000)

@pytest.fixture
def service(signed):
    from fastapi.testclient import TestClient
    now=[900];a=Activation("lab");a.activate(verify(signed),expected_generation=0,now=now[0])
    principals=[Principal("valid","lab",frozenset({"a"})),Principal("other","other",frozenset({"a"}))]
    client=TestClient(create_app(a,principals,clock=lambda:now[0]))
    body={"asset_id":"a","observed_at":899,"schema":SCHEMA_ID,
          "telemetry":dict(zip(FEATURES,[130,60,5,.5]))}
    return client,body,now,{"Authorization":"Bearer valid"}

def test_service_valid(service):
    c,b,_,h=service
    assert c.get("/live").status_code==200 and c.get("/ready").status_code==200
    r=c.post("/infer",json=b,headers=h);assert r.status_code==200
    assert r.json()["model_version"]==2 and r.json()["status"]=="advisory"

def test_unauthorized(service):
    c,b,_,h=service
    assert c.post("/infer",json=b).status_code==401
    assert c.post("/infer",json=b,headers={"Authorization":"Bearer other"}).status_code==403
    assert c.post("/infer",json=dict(b,asset_id="b"),headers=h).status_code==403

@pytest.mark.parametrize("update",[{"observed_at":100},{"observed_at":901},{"schema":"wrong"},
    {"telemetry":dict(zip(FEATURES,["130",60,5,.5]))},
    {"telemetry":dict(zip(FEATURES,[130,60,5,True]))},
    {"telemetry":dict(zip(FEATURES,[130,60,5,2]))}])
def test_bad_observations(service,update):
    c,b,_,h=service
    assert c.post("/infer",json=dict(b,**update),headers=h).status_code==422

def test_body_and_expiry(service):
    c,b,now,h=service
    assert c.post("/infer",content=b"x"*4100,headers=h).status_code==413
    now[0]=1000
    assert c.get("/ready").status_code==503
    assert c.post("/infer",json=dict(b,observed_at=1000),headers=h).status_code==503

def test_batching():
    requests=[Request(str(i),"a" if i%2 else "b",1,i*.01,9) for i in range(50)]
    r=simulate(requests,max_batch=4,max_wait_ms=1,max_queue=3)
    assert len(r)==50 and len({v["id"] for v in r})==50
    assert all(v["batch"]<=4 for v in r)
    assert any(v["status"]=="overload" for v in r)
    assert all(v["latency_ms"]<=9 for v in r if v["status"]=="complete")

def test_expired_batch():
    assert simulate([Request("a","scope",1,0,.1)],1,0)[0]["status"]=="expired"

def test_vision():
    pytest.importorskip("cv2")
    from projects.deployment.vision_pipeline import Frame,CameraPipeline,fixture
    p=CameraPipeline(["a"])
    frame=Frame("a",1,10,fixture(True,1))
    assert p.inspect(frame,10.1)["review_recommended"]
    for bad in (frame,Frame("b",2,10,fixture(False,2)),Frame("a",2,10,b"invalid")):
        with pytest.raises(ValueError):p.inspect(bad,10.1)
    with pytest.raises(ValueError):p.inspect(Frame("a",3,10,fixture(False,2)),13)
    assert not p.inspect(Frame("a",2,10,fixture(False,2)),10.1)["review_recommended"]

def test_gpu_cpu():
    pytest.importorskip("torch")
    from projects.deployment.gpu_lab import run
    assert run("cpu",width=16,batch=2,repeats=4)["device"]=="cpu"

def test_triton_client_request():
    pytest.importorskip("tritonclient.http")
    from projects.deployment.recipes.triton_client import make_input
    x=np.array([[135,60,5,.55]],np.float32)
    tensor=make_input(x)
    assert tensor.name()=="telemetry" and tensor.shape()==[1,4] and tensor.datatype()=="FP32"

def test_duplicate_json(service):
    import json
    c,b,_,h=service
    payload=json.dumps(b)[:-1]+',"asset_id":"a"}'
    assert c.post("/infer",content=payload,headers=h).status_code==422

def test_result_expired_during_inference():
    from fastapi.testclient import TestClient
    now=[10]
    def infer(x):
        now[0]=20
        return np.array([.2])
    a=Activation("lab");a.activate(Release("lab",1,20,.5,infer),expected_generation=0,now=10)
    client=TestClient(create_app(a,[Principal("valid","lab",frozenset({"a"}))],clock=lambda:now[0]))
    body={"asset_id":"a","observed_at":10,"schema":SCHEMA_ID,
          "telemetry":dict(zip(FEATURES,[130,60,5,.5]))}
    assert client.post("/infer",json=body,headers={"Authorization":"Bearer valid"}).status_code==503

def test_invalid_inference_output():
    from fastapi.testclient import TestClient
    a=Activation("lab")
    a.activate(Release("lab",1,20,.5,lambda x: np.array([np.nan])),expected_generation=0,now=10)
    client=TestClient(create_app(a,[Principal("valid","lab",frozenset({"a"}))],clock=lambda:10))
    body={"asset_id":"a","observed_at":10,"schema":SCHEMA_ID,
          "telemetry":dict(zip(FEATURES,[130,60,5,.5]))}
    assert client.post("/infer",json=body,headers={"Authorization":"Bearer valid"}).status_code==503
