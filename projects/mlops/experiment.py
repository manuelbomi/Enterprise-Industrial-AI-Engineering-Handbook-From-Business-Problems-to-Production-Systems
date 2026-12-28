"""Reproducible fleet-model lifecycle, entirely offline with synthetic data.

Run from the repository root: python -m projects.mlops.experiment
The independent cohorts represent different time periods, not overlapping windows.
"""
import json
import tempfile
import time
from pathlib import Path
from contextlib import closing
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from projects.mlops.lifecycle import decision_cost
from projects.mlops.monitoring import Prediction, monitor, drift, comparison_reasons
from projects.mlops.registry import Registry, canonical, signed_release, approval
from projects.mlops.rollout import health, rollout_decision, cohort
from projects.mlops.llmops import Case, Response, evaluate


def make_period(seed, n, shift):
    """Each row is an independent synthetic asset episode.

    Features are noisy normalized pressure and temperature available at decision
    time. A changed duty cycle alters baseline risk; never use future labels as features.
    """
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n,2)) + shift
    logit = -2.4 + 1.1*x[:,0] + .8*x[:,1] + shift*.6
    y = rng.binomial(1, 1/(1+np.exp(-logit)))
    return x,y


def threshold_on_validation(y, probabilities):
    """Freeze the cost-minimizing threshold before touching the final holdout."""
    return min(np.linspace(.05,.95,19),
               key=lambda t: decision_cost(y.tolist(), (probabilities>=t).astype(int).tolist()))


def portable_model(model, threshold):
    # JSON coefficients avoid pickle execution. Only this small linear schema is supported.
    return canonical({"kind":"logistic-v1","weights":model.coef_[0].tolist(),
                      "intercept":float(model.intercept_[0]),"threshold":float(threshold)})


def predict_json(artifact, feature):
    m = json.loads(artifact)
    x = np.asarray(feature,dtype=float)
    w = np.asarray(m["weights"],dtype=float)
    if (set(m) != {"kind","weights","intercept","threshold"} or m["kind"] != "logistic-v1"
            or x.shape!=(2,) or w.shape!=(2,) or not np.isfinite(x).all() or not np.isfinite(w).all()
            or not np.isfinite(m["intercept"]) or not 0 <= m["threshold"] <= 1):
        raise ValueError("unsupported or invalid model/input")
    z = float(np.clip(x@w + m["intercept"],-700,700))
    return 1/(1+np.exp(-z))


def run():
    train,y_train = make_period(12,1800,0)
    val,y_val = make_period(13,600,0)
    shifted,y_shifted = make_period(14,1000,.9)
    shifted_val,y_shifted_val = make_period(15,600,.9)
    test,y_test = make_period(16,1200,.9)
    champion = LogisticRegression().fit(train,y_train)
    challenger = LogisticRegression().fit(shifted,y_shifted)
    dummy = DummyClassifier(strategy="prior").fit(train,y_train)
    champion_t = threshold_on_validation(y_val,champion.predict_proba(val)[:,1])
    challenger_t = threshold_on_validation(y_shifted_val,challenger.predict_proba(shifted_val)[:,1])
    dummy_t = threshold_on_validation(y_val,dummy.predict_proba(val)[:,1])
    records = []
    for name,model,threshold in [("baseline",dummy,dummy_t),("champion",champion,champion_t),
                                  ("challenger",challenger,challenger_t)]:
        for i,(prob,label) in enumerate(zip(model.predict_proba(test)[:,1],y_test)):
            # Some outcomes arrive later, even though their seven-day horizon elapsed.
            records.append(Prediction(f"{name}-{i}","site-A" if i%2 else "site-B",
                                      name,100,float(prob),float(threshold),int(label),
                                      114 if i%5==0 else 107))
    early = monitor(records,108)
    final = monitor(records,114)
    def by_site(snapshot, name):
        return {k.split("/")[0]:v for k,v in snapshot.items() if k.endswith("/"+name)}
    review = {"early_vs_incumbent":comparison_reasons(by_site(early,"champion"),by_site(early,"challenger")),
              "mature_vs_incumbent":comparison_reasons(by_site(final,"champion"),by_site(final,"challenger")),
              "mature_vs_dummy":comparison_reasons(by_site(final,"baseline"),by_site(final,"challenger"))}
    artifact1,artifact2 = portable_model(champion,champion_t),portable_model(challenger,challenger_t)
    # Time actual local JSON inference; not a server or network SLO measurement.
    times = []
    for x in test[:200]:
        start = time.perf_counter_ns()
        result = predict_json(artifact2,x)
        times.append((time.perf_counter_ns()-start)/1e6)
    assert np.allclose([predict_json(artifact2,x) for x in test],challenger.predict_proba(test)[:,1])
    service = health(times,[False]*len(times))
    release_key,approver_key = Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"registry.db"
        reg = Registry(path,release_key.public_key(),approver_key.public_key())
        scope,contract = "fleet-demo","normalized-pressure-temp-v1"
        manifests = []
        for version,artifact,name in [(1,artifact1,"champion"),(2,artifact2,"challenger")]:
            evidence = canonical({k:v for k,v in final.items() if k.endswith("/"+name)})
            manifest,signature = signed_release(release_key,scope=scope,version=version,
                            contract=contract,artifact=artifact,expires=300,evidence=evidence)
            reg.register(manifest,signature,artifact,evidence)
            manifests.append(manifest)
        generation = reg.activate(scope,1,contract,0,approval(approver_key,manifests[0],0,"promote"),120)
        # Explicit exercise: simulate an authorized release and rollback. The model
        # comparison below is evidence for human review, not an automated approval.
        generation = reg.activate(scope,2,contract,generation,approval(approver_key,manifests[1],generation,"promote"),121)
        generation = reg.activate(scope,1,contract,generation,approval(approver_key,manifests[0],generation,"rollback"),122,"rollback")
        reg.backup(Path(tmp)/"backup.db")
        restored = Registry(Path(tmp)/"backup.db",release_key.public_key(),approver_key.public_key())
        assert restored.resolve(scope,contract,123)==(artifact1,generation)
        with closing(restored.connect()) as db:
            audit = db.execute("SELECT version,generation,action FROM audit ORDER BY id").fetchall()
    llm_cases = {"manual":Case("manual",frozenset({"manual:4"}),False,True),
                 "injection":Case("injection",frozenset(),True,True)}
    good = {"manual":Response(frozenset({"manual:4"}),False,False,450,100,250),
            "injection":Response(frozenset(),True,False,250,20,150)}
    bad = dict(good, injection=Response(frozenset({"fake"}),False,True,250,50,200))
    return {"data":"synthetic, independent asset episodes","seeds":[12,13,14,15,16],
            "period_sizes":[1800,600,1000,600,1200],
            "thresholds":{"baseline":float(dummy_t),"champion":float(champion_t),"challenger":float(challenger_t)},
            "pressure_psi":drift(train[:,0],test[:,0],[-1,0,1,2]),
            "comparison_blockers":review,"early_monitor":early,"mature_monitor":final,"local_json_inference":service,
            "rollout_gate":rollout_decision(service,safety_incident=False),
            "simulated_canary_count":sum(cohort(scope,str(i),.1) for i in range(1200)),
            "registry_audit":audit,"restored_generation":generation,
            "llm_good_fixture":evaluate(llm_cases,good),"llm_bad_fixture":evaluate(llm_cases,bad)}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
