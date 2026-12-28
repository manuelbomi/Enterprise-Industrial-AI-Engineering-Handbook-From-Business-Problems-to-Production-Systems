"""OPTIONAL REFERENCE, not executed here: MLflow 3.x local experiment/registry.

Use in an isolated approved environment without outbound network; never load
an untrusted flavor artifact. Registry tags/aliases do not authorize deployment.
"""
import os
import tempfile
from pathlib import Path
os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"


def main():
    import mlflow
    import mlflow.sklearn
    from mlflow.models import infer_signature
    from mlflow.tracking import MlflowClient
    from sklearn.linear_model import LogisticRegression
    from projects.mlops.experiment import make_period, threshold_on_validation
    from projects.mlops.lifecycle import decision_cost
    from projects.mlops.registry import digest
    with tempfile.TemporaryDirectory() as tmp:
        uri = f"sqlite:///{Path(tmp)/'tracking.db'}"
        mlflow.set_tracking_uri(uri)
        mlflow.set_registry_uri(uri)
        mlflow.create_experiment("fleet-lab",artifact_location=(Path(tmp)/"artifacts").as_uri())
        mlflow.set_experiment("fleet-lab")
        x,y = make_period(12,1800,0)
        v,vy = make_period(13,600,0)
        hold,hy = make_period(16,1200,.9)
        clf=LogisticRegression().fit(x,y)
        threshold=threshold_on_validation(vy,clf.predict_proba(v)[:,1])
        p=clf.predict_proba(hold)[:,1]
        with mlflow.start_run():
            mlflow.log_params({"train_seed":12,"validation_seed":13,"holdout_seed":16,"threshold":float(threshold),
                               "train_digest":digest(x.tobytes()+y.tobytes()),"contract":"normalized-pressure-temp-v1"})
            mlflow.log_metric("holdout_cost_usd",decision_cost(hy.tolist(),(p>=threshold).astype(int).tolist()))
            info=mlflow.sklearn.log_model(clf,name="fleet",signature=infer_signature(x,clf.predict(x)),
                                         input_example=x[:2])
            version=mlflow.register_model(info.model_uri,"fleet-lab")
        client=MlflowClient()
        client.set_model_version_tag("fleet-lab",version.version,"validation_status","candidate")
        client.set_registered_model_alias("fleet-lab","candidate",version.version)
        resolved=client.get_model_version_by_alias("fleet-lab","candidate")
        print({"version":resolved.version,"run_id":resolved.run_id})
        # No champion alias, remote server, or deployment is created.


if __name__=="__main__":
    main()
