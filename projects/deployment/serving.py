"""Local ASGI reference for a bounded advisory inference endpoint.

Bearer mapping is a toy identity fixture, not an enterprise identity provider.
Use TLS, validated workload identities and gateway body limits in production.
No actuator or maintenance work order is invoked.
"""
from dataclasses import dataclass
import hmac
import json
import threading
import time
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import JSONResponse
import numpy as np
from projects.deployment.data import SCHEMA_ID,FEATURES,validate_matrix

MAX_BODY=4096
MAX_AGE=120
@dataclass(frozen=True)
class Principal:
    token:str
    scope:str
    assets:frozenset


def unique_json_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON field")
        result[key]=value
    return result


def create_app(activation,principals,clock=time.time,max_in_flight=2):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    slots=threading.BoundedSemaphore(max_in_flight)
    def identify(request):
        header=request.headers.get("authorization","")
        if len(header)>1024 or not header.startswith("Bearer "):
            raise HTTPException(401,"unauthorized")
        token=header[7:]
        for principal in principals:
            if hmac.compare_digest(token.encode(),principal.token.encode()):
                return principal
        raise HTTPException(401,"unauthorized")
    @app.get("/live")
    def live(): return {"status":"live"}
    @app.get("/ready")
    def ready():
        try: activation.snapshot(clock())
        except ValueError: raise HTTPException(503,"no approved release")
        return {"status":"ready"}
    @app.post("/infer")
    async def infer(request:Request):
        principal=identify(request)
        if principal.scope!=activation.scope:raise HTTPException(403,"scope denied")
        # Stream and bound bytes; Content-Length alone is not a reliable limit.
        buf=bytearray()
        async for chunk in request.stream():
            if len(buf)+len(chunk)>MAX_BODY: raise HTTPException(413,"body too large")
            buf.extend(chunk)
        try:
            obj=json.loads(buf,object_pairs_hook=unique_json_object)
            if not isinstance(obj,dict) or set(obj)!={"asset_id","observed_at","schema","telemetry"}:
                raise ValueError()
            if not isinstance(obj["asset_id"],str):raise ValueError()
            if obj["asset_id"] not in principal.assets:raise HTTPException(403,"asset denied")
            observed=obj["observed_at"];values=obj["telemetry"]
            if (obj["schema"]!=SCHEMA_ID or type(observed) not in (int,float)
                or not np.isfinite(observed) or not 0<=clock()-observed<=MAX_AGE
                or not isinstance(values,dict) or set(values)!=set(FEATURES)
                or any(type(v) not in (int,float) for v in values.values())):raise ValueError()
            x=validate_matrix(np.array([[values[k] for k in FEATURES]],dtype=np.float32))
        except (ValueError,TypeError,OverflowError,RecursionError):
            raise HTTPException(422,"invalid or stale observation")
        if not slots.acquire(blocking=False):raise HTTPException(429,"overloaded")
        try:
            try: release,generation=activation.snapshot(clock())
            except ValueError:raise HTTPException(503,"no approved release")
            # Use a worker rather than block the async event loop. Timeout controls
            # need a bounded queue and runtime cancellation/process isolation.
            from starlette.concurrency import run_in_threadpool
            try:
                p=float((await run_in_threadpool(release.infer,x))[0])
                if not np.isfinite(p) or not 0<=p<=1:raise ValueError()
            except Exception:raise HTTPException(503,"inference unavailable")
            # A release can expire or be replaced during the computation.
            # Re-check before publishing an advisory result.
            try: current,new_generation=activation.snapshot(clock())
            except ValueError:raise HTTPException(503,"release expired")
            if current is not release or new_generation!=generation or not 0<=clock()-observed<=MAX_AGE:
                raise HTTPException(503,"result no longer current")
            return JSONResponse({"status":"advisory","model_version":release.version,
                                 "failure_probability":p,"review_recommended":p>=release.threshold})
        finally: slots.release()
    return app
