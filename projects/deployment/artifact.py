"""Signed offline model artifact and atomic, in-memory reference activation.

Educational trust boundary: a pinned public key and approved release metadata
come from an independent release authority. Never trust a key inside a bundle.
No artifact is downloaded. No industrial control or remote deployment.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import threading
import numpy as np
from projects.deployment.data import SCHEMA_ID,FEATURES,validate_matrix
from projects.deployment.runtimes import Ort

MAX_MODEL_BYTES=5_000_000
GOLDEN=np.array([[135,60,5,.55]],dtype=np.float32)


def canonical(manifest):
    return json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def sign_bundle(model_bytes,signer,scope,version,expires_at,threshold):
    """Executed by release tooling, not the endpoint. The private key stays there."""
    reference=float(Ort(model_bytes)(GOLDEN)[0])
    manifest={"schema":SCHEMA_ID,"features":list(FEATURES),"scope":scope,
              "version":version,"expires_at":expires_at,"threshold":threshold,
              "size":len(model_bytes),"sha256":hashlib.sha256(model_bytes).hexdigest(),
              "golden_probability":reference}
    payload=canonical(manifest)
    return payload,signer.sign(payload)


@dataclass(frozen=True)
class Release:
    scope:str
    version:int
    expires_at:int
    threshold:float
    infer:object


def verify_bundle(model_bytes,payload,signature,trusted_key,*,scope,approved_version,now):
    """Authenticate bytes before parsing ONNX, then check contract and a golden row.

    Verify independent approval (scope and exact version); a signed older model
    is not automatically authorized for activation. Expiry does not extend
    while disconnected. Use an independently monitored clock in real systems.
    """
    import onnx
    if not isinstance(model_bytes,bytes) or not 0<len(model_bytes)<=MAX_MODEL_BYTES:
        raise ValueError("model size limit")
    if not isinstance(payload,bytes) or len(payload)>8192 or len(signature)!=64:
        raise ValueError("manifest size limit")
    trusted_key.verify(signature,payload)  # InvalidSignature on tampering
    m=json.loads(payload)
    required={"schema","features","scope","version","expires_at","threshold","size","sha256","golden_probability"}
    if not isinstance(m,dict) or set(m)!=required or canonical(m)!=payload:
        raise ValueError("invalid manifest fields")
    if (m["schema"]!=SCHEMA_ID or m["features"]!=list(FEATURES) or m["scope"]!=scope
        or type(m["version"]) is not int or m["version"]!=approved_version
        or type(m["expires_at"]) is not int or now>=m["expires_at"]
        or type(m["size"]) is not int or m["size"]!=len(model_bytes)
        or m["sha256"]!=hashlib.sha256(model_bytes).hexdigest()):
        raise ValueError("manifest contract, version, scope, digest or expiry")
    for k in ("threshold","golden_probability"):
        if type(m[k]) not in (int,float) or not np.isfinite(m[k]) or not 0<=m[k]<=1:
            raise ValueError("invalid probability")
    graph=onnx.load_model_from_string(model_bytes)
    # The lab uses a small allowlist; prohibit external tensors, nested graphs,
    # custom operators and local functions. General models need a larger review.
    allowed={"Sub","Div","Gemm","MatMul","Add","Relu","Sigmoid","Constant"}
    if (graph.functions or graph.training_info
        or any(op.domain not in ("","ai.onnx") or op.op_type not in allowed for op in graph.graph.node)
        or any(a.type in (onnx.AttributeProto.GRAPH,onnx.AttributeProto.GRAPHS,
                          onnx.AttributeProto.TENSOR,onnx.AttributeProto.TENSORS)
               for op in graph.graph.node for a in op.attribute)
        or graph.graph.sparse_initializer
        or any(t.data_location==onnx.TensorProto.EXTERNAL or t.external_data for t in graph.graph.initializer)):
        raise ValueError("model outside approved lab graph subset")
    onnx.checker.check_model(graph)
    # Load the verified immutable bytes, not a filename that could change.
    runtime=Ort(model_bytes)
    ins=runtime.session.get_inputs();outs=runtime.session.get_outputs()
    if (len(ins)!=1 or ins[0].name!="telemetry" or ins[0].type!="tensor(float)"
        or len(ins[0].shape)!=2 or ins[0].shape[1]!=4 or len(outs)!=1
        or outs[0].name!="failure_probability" or outs[0].type!="tensor(float)"
        or len(outs[0].shape)!=2 or outs[0].shape[1]!=1):
        raise ValueError("model I/O contract mismatch")
    golden=float(runtime(GOLDEN)[0])
    if abs(golden-m["golden_probability"])>1e-5:
        raise ValueError("golden self-test failed")
    return Release(scope,m["version"],m["expires_at"],float(m["threshold"]),runtime)


class Activation:
    """Atomic handoff in one process. Persistent anti-rollback state is not simulated."""
    def __init__(self,scope):
        self.scope=scope;self._release=None;self._generation=0;self._lock=threading.Lock()
    def activate(self,release,*,expected_generation,now):
        with self._lock:
            if (expected_generation!=self._generation or release.scope!=self.scope
                or now>=release.expires_at):
                raise ValueError("activation rejected")
            # Caller must have verified independent version approval, even for rollback.
            self._release=release;self._generation+=1
            return self._generation
    def snapshot(self,now):
        with self._lock:
            if self._release is None or now>=self._release.expires_at:
                raise ValueError("no current approved model")
            return self._release,self._generation
