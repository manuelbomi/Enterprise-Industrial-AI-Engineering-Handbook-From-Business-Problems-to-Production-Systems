"""Contract → durable event windows → signed release → scoped inference → review.

Actual SQLite stream checkpoint + cryptographic registry imported from Volumes
10/12. This integrates finalized pressure windows with a tiny logistic JSON
artifact. No Kafka, MLflow server, remote serving or real OT traffic.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from sklearn.linear_model import LogisticRegression
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from projects.data_engineering.streaming import run as stream_run
from projects.mlops.registry import Registry, signed_release, approval, canonical
from projects.mlops.experiment import portable_model, predict_json
from projects.mlops.monitoring import Prediction, monitor
from projects.capstones.common import metric, choose_threshold, write_reviews, emit


CONTRACT="pressure-window-bar-count-v1"


def synthetic(seed,n,shift):
    rng=np.random.default_rng(seed)
    pressure=rng.normal(125+shift,18,n)
    count=rng.integers(1,7,n)
    x=np.column_stack(((pressure-125)/20,(count-3)/2))
    y=rng.binomial(1,1/(1+np.exp(-(-1.4+.8*x[:,0]-.3*x[:,1]))))
    return x,y


def features(row, scope):
    tenant,site,asset,bucket,count,mean=row
    # Trusted scope comes from compiled demo configuration, not caller text.
    if tenant!=scope or not isinstance(bucket,int) or not np.isfinite(mean) or not 0<mean<=500 or not 1<=count<=10000:
        raise ValueError("wrong scope or malformed finalized window")
    return [(mean-125)/20,(count-3)/2]


def run():
    stream=stream_run()    # actual crash rollback, offset replay and late disposition
    train,y=synthetic(1461,800,0);val,vy=synthetic(1462,200,1);test,ty=synthetic(1463,200,4)
    incumbent=LogisticRegression(C=.15).fit(train,y)
    candidate=LogisticRegression(C=1).fit(train,y)
    result={};artifacts=[]
    for name,model in [("incumbent",incumbent),("candidate",candidate)]:
        pv=model.predict_proba(val)[:,1];pt=model.predict_proba(test)[:,1]
        t=choose_threshold(vy,pv,50,500)
        result[name]=metric(ty,pt,t,50,500)
        blob=portable_model(model,t)
        assert np.allclose([predict_json(blob,x) for x in test],pt)
        artifacts.append(blob)
    baseline_t=choose_threshold(vy,np.full(len(val),y.mean()),50,500)
    result["prior"]=metric(ty,np.full(len(test),y.mean()),baseline_t,50,500)
    signer=Ed25519PrivateKey.generate();approver=Ed25519PrivateKey.generate()
    scope="division-a"; proposals=[];blocked=0
    with TemporaryDirectory() as tmp:
        reg=Registry(Path(tmp)/"release.db",signer.public_key(),approver.public_key())
        manifests=[]
        for i,blob in enumerate(artifacts,1):
            evidence=canonical(result[("incumbent","candidate")[i-1]])
            manifest,signature=signed_release(signer,scope=scope,version=i,contract=CONTRACT,
                                             artifact=blob,expires=500,evidence=evidence)
            reg.register(manifest,signature,blob,evidence);manifests.append(manifest)
        gen=reg.activate(scope,1,CONTRACT,0,approval(approver,manifests[0],0,"promote"),100)
        # Scripted authorization drill only; not automatic promotion based on results.
        gen=reg.activate(scope,2,CONTRACT,gen,approval(approver,manifests[1],gen,"promote"),101)
        blob,actual=reg.resolve(scope,CONTRACT,102);assert gen==actual
        for row in stream["finalized_windows"]:
            try: x=features(row,scope)
            except ValueError: blocked+=1;continue
            score=float(predict_json(blob,x))
            proposals.append((f"{row[2]}-{row[3]}",{"risk_probability":score,"release_generation":gen,
                                                    "count":row[4],"pressure_mean_bar":row[5]}))
        gen=reg.activate(scope,1,CONTRACT,gen,approval(approver,manifests[0],gen,"rollback"),103,"rollback")
        reg.backup(Path(tmp)/"restore.db")
        restored=Registry(Path(tmp)/"restore.db",signer.public_key(),approver.public_key())
        assert restored.resolve(scope,CONTRACT,104)==(artifacts[0],gen)
        failures={}
        for name,sc,contract,now in [("wrong_scope","division-b",CONTRACT,104),
                                      ("wrong_contract",scope,"unknown",104),("expired",scope,CONTRACT,500)]:
            try: restored.resolve(sc,contract,now)
            except ValueError: failures[name]="abstained"
            else: raise RuntimeError("fail-open release")
    rows=[Prediction(str(i),scope,"candidate",100,float(p),result["candidate"]["threshold"],int(label),107 if i%5 else 114)
          for i,(p,label) in enumerate(zip(candidate.predict_proba(test)[:,1],ty))]
    return {"stream":stream,"seeds":[1461,1462,1463],"sizes":[800,200,200],"holdout":result,
            "maturity_early":monitor(rows,108),"maturity_final":monitor(rows,114),
            "cross_scope_windows_blocked":blocked,"restored_generation":gen,
            "failure_gates":failures,"ledger":write_reviews(scope,"platform-review",proposals,"signed-generation-2"),
            "boundary":"Ephemeral keys, scoped local artifact, scripted approval/rollback; no actual external model-serving integration."}


if __name__=="__main__":emit(run)
