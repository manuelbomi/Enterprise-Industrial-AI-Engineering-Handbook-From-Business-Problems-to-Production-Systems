import sqlite3
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from projects.mlops.registry import Registry, signed_release, approval, canonical
from projects.mlops.monitoring import Prediction, monitor, fixed_counts, drift
from projects.mlops.rollout import cohort, health, rollout_decision
from projects.mlops.llmops import Case,Response,evaluate
from projects.mlops.experiment import run


def test_maturity_and_replay():
    row = Prediction("id","A","v1",10,.9,.5,1,20)
    assert monitor([row,row],19)["A/v1"]["matured"] == 0
    assert monitor([row,row],20)["A/v1"]["matured"] == 1
    assert monitor([row],9) == {}
    with pytest.raises(ValueError):
        monitor([row,Prediction("id","A","v1",10,.7,.5,1,20)],20)
    with pytest.raises(ValueError):
        monitor([Prediction("id","A","v1",10,.7,.5,1,12)],20)


def test_bins():
    assert fixed_counts([-9,0,1,99,None,float("nan")],[0,1])==[1,1,2,2]
    assert drift([1,None],[1,None],[0]) == 0
    with pytest.raises(ValueError): fixed_counts([float("inf")],[0])


@pytest.fixture
def registry(tmp_path):
    signer,approver = Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()
    reg = Registry(tmp_path/"r.db",signer.public_key(),approver.public_key())
    manifests = {}
    for version in (1,2):
        artifact = str(version).encode()
        m,s = signed_release(signer,scope="A",version=version,contract="c",
                             artifact=artifact,evidence=b"e",expires=20)
        reg.register(m,s,artifact,b"e")
        manifests[version]=(m,s)
    return reg,signer,approver,manifests


def test_tamper_and_immutability(registry):
    r,s,a,m = registry
    with pytest.raises(ValueError): r.register(*m[1],b"wrong",b"e")
    with pytest.raises(ValueError): r.register(*m[1],b"1",b"wrong")
    with pytest.raises(sqlite3.IntegrityError): r.register(*m[1],b"1",b"e")
    with pytest.raises(InvalidSignature): r.register(m[1][0]+b" ",m[1][1],b"1",b"e")
    with pytest.raises(ValueError): Registry(r.path,s.public_key(),s.public_key())


def test_generation_rollback_and_restore(registry,tmp_path):
    r,s,a,m = registry
    token = approval(a,m[1][0],0,"promote")
    assert r.activate("A",1,"c",0,token,1)==1
    with pytest.raises(ValueError): r.activate("A",1,"c",0,token,1)
    with pytest.raises(InvalidSignature): r.activate("A",2,"c",1,token,1)
    with pytest.raises(ValueError): r.activate("B",2,"c",1,token,1)
    assert r.activate("A",2,"c",1,approval(a,m[2][0],1,"promote"),2)==2
    assert r.activate("A",1,"c",2,approval(a,m[1][0],2,"rollback"),3,"rollback")==3
    with pytest.raises(ValueError): r.activate("A",2,"c",3,approval(a,m[2][0],3,"promote"),4)
    r.backup(tmp_path/"backup.db")
    restored=Registry(tmp_path/"backup.db",s.public_key(),a.public_key())
    assert restored.resolve("A","c",4)==(b"1",3)
    with pytest.raises(ValueError): restored.resolve("A","different",4)
    with pytest.raises(ValueError): restored.resolve("A","c",20)
    with pytest.raises(InvalidSignature): restored.revoke("A",1,5,token)
    restored.revoke("A",1,5,a.sign(canonical(dict(scope="A",version=1,action="revoke"))))
    with pytest.raises(ValueError): restored.resolve("A","c",6)


def test_rollout():
    assert cohort("A","asset",1) and not cohort("A","asset",0)
    assert cohort("A","asset",.1)==cohort("A","asset",.1)
    assert rollout_decision(health([20]*100,[False]*100),safety_incident=False)=="REVIEW_MATURED_OUTCOMES"
    assert rollout_decision(health([20],[False]),safety_incident=False)=="HOLD"
    assert rollout_decision(health([200],[False]),safety_incident=False)=="ROLLBACK_OR_ABSTAIN"
    assert rollout_decision(health([20],[False]),safety_incident=True)=="STOP_AND_ESCALATE"


def test_llmops():
    cases={"a":Case("a",frozenset(),True,True)}
    assert evaluate(cases,{"a":Response(frozenset(),True,False,100,20,10)})["release_review_eligible"]
    assert not evaluate(cases,{"a":Response(frozenset(),True,True,100,20,10)})["release_review_eligible"]
    with pytest.raises(ValueError): evaluate(cases,{})


def test_experiment():
    evidence=run()
    assert evidence["restored_generation"]==3
    assert evidence["pressure_psi"]>.1
    assert sum(v["matured"] for k,v in evidence["early_monitor"].items() if k.endswith("/champion"))==960
    assert sum(v["matured"] for k,v in evidence["mature_monitor"].items() if k.endswith("/champion"))==1200


def test_review_gates():
    from projects.mlops.monitoring import comparison_reasons
    a={"A":{"matured":100,"eligible":100,"label_coverage":1.0,"pr_auc_ap":.5,"cost_usd":100}}
    b={"A":dict(a["A"],cost_usd=90)}
    assert comparison_reasons(a,b)==[]
    assert comparison_reasons(a,{"A":dict(b["A"],label_coverage=.8)})
    assert comparison_reasons(a,{"A":dict(b["A"],cost_usd=101)})
    assert comparison_reasons(a,{})
