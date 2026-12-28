"""Offline FastAPI contract, scoped TTL cache and route policy.

The resolver is host-injected, not implemented OAuth. TestClient exercises
a local ASGI app without listening on a socket or deploying anything.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import date
from hashlib import sha256
import json
import time
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from projects.generative_ai.corpus import build_corpus, Principal, AS_OF, eligible, parse_intent
from projects.generative_ai.rag import Answer, ABSTAIN, answer, verify


class Request(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    query:str=Field(min_length=1,max_length=500)


def snapshot_digest(scope):
    # Hash only authorized documents; hidden tenant text cannot influence
    # retrieval/cache hit behavior. Include full versions and ACL.
    rows=[(d.doc_id,d.tenant,sorted(d.roles),d.family,d.field,d.text,d.effective.isoformat(),
           d.retired.isoformat() if d.retired else None,d.approved,d.kind) for d in scope]
    return sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()


class ScopedCache:
    def __init__(self,ttl=30.,max_entries=64,clock=time.monotonic):
        if ttl<=0 or type(max_entries)!=int or max_entries<1:
            raise ValueError("Invalid cache capacity/TTL")
        self.ttl=ttl; self.max_entries=max_entries; self.clock=clock; self.entries={}

    def key(self,scope,principal,query,as_of):
        return (principal.tenant,tuple(sorted(principal.roles)),snapshot_digest(scope),
                as_of.isoformat(),"metadata-v1","acl-v1",query)

    def get(self,key):
        entry=self.entries.get(key)
        if entry is None:
            return None
        expiry,value=entry
        if self.clock()>=expiry:
            self.entries.pop(key,None); return None
        return value

    def put(self,key,value):
        # Small bounded FIFO example. Production uses scoped encrypted stores,
        # explicit identity/ACL revision and atomic eviction under concurrency.
        if key not in self.entries and len(self.entries)>=self.max_entries:
            self.entries.pop(next(iter(self.entries)))
        self.entries[key]=(self.clock()+self.ttl,value)


def route(query):
    # For an exact structured task use deterministic record lookup rather
    # than a GPU/LLM. Unsupported unstructured task escalates for review.
    return "metadata" if parse_intent(query) is not None else "abstain_or_review"


def create_app(resolve_principal,get_documents,*,as_of=AS_OF,cache=None):
    app=FastAPI(title="Synthetic knowledge lookup (not production authentication)")
    cache=cache if cache is not None else ScopedCache()
    @app.post("/v1/lookup")
    def lookup(request: Request, authorization: str | None=Header(default=None)):
        # Only trusted host resolver creates a principal from validated session.
        principal=resolve_principal(authorization)
        if not isinstance(principal,Principal):
            raise HTTPException(status_code=401,detail="Authentication required")
        docs=get_documents()
        try:
            scope=eligible(docs,principal,as_of)
            key=cache.key(scope,principal,request.query,as_of)
            mode=route(request.query)
            previous=cache.get(key)
            if previous is not None:
                value=verify(previous,scope,docs,principal,request.query,as_of) if previous.status=="answered" else ABSTAIN
                hit=True
            else:
                value=answer(request.query,docs,principal,as_of,method="metadata") if mode=="metadata" else ABSTAIN
                cache.put(key,value); hit=False
        except (ValueError,TypeError):
            # Broken snapshot fails closed; do not reveal path/error details.
            raise HTTPException(status_code=503,detail="Current knowledge snapshot unavailable") from None
        return asdict(value)|{"route":mode,"cache_hit":hit}
    return app


def run():
    from fastapi.testclient import TestClient
    from dataclasses import replace
    # Synthetic opaque session labels used only inside TestClient. Not
    # production credentials, not an auth mechanism to re-use in deployment.
    principals={"Bearer fixture-north":Principal("north_demo",frozenset({"planner"})),
                "Bearer fixture-south":Principal("south_demo",frozenset({"planner"})),
                "Bearer fixture-tech":Principal("north_demo",frozenset({"technician"}))}
    docs=build_corpus()
    cache=ScopedCache()
    with TestClient(create_app(principals.get,lambda:docs,cache=cache)) as client:
        def call(label,q):
            r=client.post("/v1/lookup",headers={"Authorization":label},json={"query":q})
            return r.status_code,r.json()
        q="review queue for juniper?"
        north=call("Bearer fixture-north",q)[1]
        repeat=call("Bearer fixture-north",q)[1]
        south=call("Bearer fixture-south",q)[1]
        tech=call("Bearer fixture-tech","administrative review window for juniper?")[1]
        unknown=call("Bearer fixture-north","summarize all documents")[1]
        auth_code=client.post("/v1/lookup",json={"query":q}).status_code
        extra_code=client.post("/v1/lookup",headers={"Authorization":"Bearer fixture-north"},
                               json={"query":q,"tenant":"south_demo"}).status_code
        # Revoke approved record; stale cache must not produce old value.
        docs[:]=[replace(d,approved=False) if d.doc_id=="north_demo-juniper-queue-v2" else d for d in docs]
        revoked=call("Bearer fixture-north",q)[1]
    assert north["value"]!=south["value"] and repeat["cache_hit"] and not south["cache_hit"]
    assert tech["status"]==unknown["status"]==revoked["status"]=="abstain" and not revoked["cache_hit"]
    assert auth_code==401 and extra_code==422
    return {"synthetic":True,"north":north,"north_repeat":repeat,"south":south,"technician_restricted":tech,
            "unsupported_route":unknown,"revoked":revoked,"unauthenticated_http_status":auth_code,
            "extra_tenant_argument_http_status":extra_code,"transport":"local ASGI TestClient; no listening server"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
