"""Run the actual ASGI endpoint against an approved local ONNX artifact.

The ephemeral signing key and bearer token have no value outside this process.
No public socket, no deployment, no secret or model written to the repository.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from projects.deployment.artifact import sign_bundle,verify_bundle,Activation
from projects.deployment.data import FEATURES,SCHEMA_ID
from projects.deployment.model import train,export
from projects.deployment.serving import create_app,Principal


def run():
    now=1000
    with TemporaryDirectory() as d:
        path=Path(d)/"model.onnx";m,t,_,_=train();export(m,path)
        blob=path.read_bytes()
    key=Ed25519PrivateKey.generate()
    payload,sig=sign_bundle(blob,key,"lab",1,now+60,t)
    release=verify_bundle(blob,payload,sig,key.public_key(),scope="lab",approved_version=1,now=now)
    active=Activation("lab");active.activate(release,expected_generation=0,now=now)
    body={"asset_id":"asset-a","observed_at":now-1,"schema":SCHEMA_ID,
          "telemetry":dict(zip(FEATURES,[135,60,5,.55]))}
    with TestClient(create_app(active,[Principal("fixture-only","lab",frozenset({"asset-a"}))],clock=lambda:now)) as client:
        headers={"Authorization":"Bearer fixture-only"}
        return {"readiness":client.get("/ready").status_code,
                "advisory":client.post("/infer",headers=headers,json=body).json(),
                "unauthenticated":client.post("/infer",json=body).status_code,
                "wrong_asset":client.post("/infer",headers=headers,json=dict(body,asset_id="other")).status_code,
                "stale":client.post("/infer",headers=headers,json=dict(body,observed_at=0)).status_code}
if __name__=="__main__":print(json.dumps(run(),indent=2))
