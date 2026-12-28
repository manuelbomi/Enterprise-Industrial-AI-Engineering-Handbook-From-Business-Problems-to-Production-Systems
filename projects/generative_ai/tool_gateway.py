"""Fail-closed model/tool boundary: an educational in-memory mock, NOT an ERP.

The model may request a read or a document-review proposal, never approve
or commit. The host constructs authenticated Actors; the demo has no network,
database, OAuth implementation, machine-control actions or real credentials.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from projects.generative_ai.corpus import Principal, eligible, AS_OF, quote_value
from projects.generative_ai.rag import answer


@dataclass(frozen=True)
class Actor:
    actor_id: str
    principal: Principal

    def __post_init__(self):
        if not isinstance(self.principal,Principal) or not re.fullmatch(r"[a-z0-9_-]{1,50}",self.actor_id):
            raise ValueError("Authenticated valid actor required")


class ReadArgs(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    query: str=Field(min_length=1,max_length=500)


class ProposalArgs(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    record_id: str=Field(min_length=1,max_length=120,pattern=r"^[a-z0-9_-]+$")
    reason: str=Field(min_length=1,max_length=160)
    idempotency_key: str=Field(min_length=1,max_length=80,pattern=r"^[a-z0-9_-]+$")


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    tenant: str
    submitted_by: str
    record_id: str
    record_digest: str
    reason: str
    idempotency_key: str
    expires_at: datetime
    digest: str


@dataclass(frozen=True)
class Approval:
    proposal_id: str
    tenant: str
    approved_by: str
    proposal_digest: str
    expires_at: datetime


class Denied(RuntimeError):
    """Do not reveal whether a restricted resource exists."""


def sha(obj):
    payload=json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    return hashlib.sha256(payload).hexdigest()


def record_digest(doc):
    # Bind approval to exact content + security-relevant metadata.
    return sha({"text":doc.text,"id":doc.doc_id,"roles":sorted(doc.roles),"tenant":doc.tenant,
                "family":doc.family,"field":doc.field,"kind":doc.kind,"approved":doc.approved,
                "effective":doc.effective.isoformat(),"retired":doc.retired.isoformat() if doc.retired else None})


def checked_time(now):
    if not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset()!=timedelta(0):
        raise ValueError("Trusted UTC clock required")


class Gateway:
    def __init__(self, docs, actors, *, as_of=AS_OF, quota=20):
        self.docs=list(docs)
        # Trusted demo identity directory; revocation is tested by removing or
        # replacing an actor. Production identity is validated on every call.
        self.actors={(a.principal.tenant,a.actor_id):a for a in actors}
        if len(self.actors)!=len(actors) or type(quota)!=int or quota<1:
            raise ValueError("Invalid demo identity directory or quota")
        self.as_of=as_of
        self.quota=quota
        self.counts={}
        self.proposals={}
        self.keys={}
        self.approvals={}
        self.outcomes={}
        self.audit=[]

    def _actor(self, actor):
        if not isinstance(actor,Actor) or self.actors.get((actor.principal.tenant,actor.actor_id))!=actor:
            raise Denied("Request not permitted")

    def _log(self, actor, event, outcome, reference=None):
        # Intentionally no raw prompt, retrieved content, reason, tokens or private values.
        self.audit.append({"actor":actor.actor_id,"tenant":actor.principal.tenant,
                           "event":event,"outcome":outcome,"reference":reference})

    def _record(self, actor, record_id):
        for doc in eligible(self.docs,actor.principal,self.as_of):
            if doc.doc_id==record_id and doc.kind=="record" and quote_value(doc) is not None:
                return doc
        raise Denied("Request not permitted")

    def _propose(self, actor, args, now):
        if not actor.principal.roles & {"planner","manager"}:
            raise Denied("Request not permitted")
        doc=self._record(actor,args.record_id)
        scope=(actor.principal.tenant,actor.actor_id,args.idempotency_key)
        payload={"tenant":actor.principal.tenant,"submitted_by":actor.actor_id,
                 "record_id":doc.doc_id,"record_digest":record_digest(doc),
                 "reason":args.reason,"idempotency_key":args.idempotency_key}
        digest=sha(payload)
        previous=self.keys.get(scope)
        if previous:
            old=self.proposals[previous]
            if old.digest!=digest or now>=old.expires_at:
                raise Denied("Request not permitted")
            return old
        proposal_id="proposal-"+digest[:24]
        proposed=Proposal(proposal_id,**payload,expires_at=now+timedelta(minutes=15),digest=digest)
        self.proposals[proposal_id]=proposed
        self.keys[scope]=proposal_id
        return proposed

    def model_tool(self, actor, name, arguments, now):
        """Allowlisted strictly typed dispatch; never route arbitrary commands."""
        self._actor(actor); checked_time(now)
        key=(actor.principal.tenant,actor.actor_id)
        used=self.counts.get(key,0)
        if used>=self.quota:
            self._log(actor,"tool","denied")
            raise Denied("Request not permitted")
        self.counts[key]=used+1
        try:
            if name=="lookup_record":
                args=ReadArgs.model_validate(arguments)
                result=asdict(answer(args.query,self.docs,actor.principal,self.as_of,method="metadata"))
            elif name=="propose_document_review":
                args=ProposalArgs.model_validate(arguments)
                p=self._propose(actor,args,now)
                result={"status":"pending_review","proposal_id":p.proposal_id,"digest":p.digest}
            else:
                raise Denied("Request not permitted")
            self._log(actor,name,"ok")
            return result
        except (ValidationError,Denied,ValueError,TypeError):
            self._log(actor,"tool","denied")
            raise Denied("Request not permitted") from None

    def approve(self, reviewer, proposal_id, digest, now):
        """Separate trusted UI/control-plane operation; NOT a model tool.

        This example intentionally uses dual control for a team workflow;
        real approval policy must be risk- and organization-specific.
        """
        self._actor(reviewer); checked_time(now)
        p=self.proposals.get(proposal_id)
        if (p is None or p.tenant!=reviewer.principal.tenant or "manager" not in reviewer.principal.roles
                or p.submitted_by==reviewer.actor_id or p.digest!=digest or now>=p.expires_at
                or p.proposal_id in self.outcomes):
            self._log(reviewer,"approve","denied")
            raise Denied("Request not permitted")
        current=self._record(reviewer,p.record_id)
        if record_digest(current)!=p.record_digest:
            raise Denied("Request not permitted")
        submitted=self.actors.get((p.tenant,p.submitted_by))
        if submitted is None or not submitted.principal.roles & {"planner","manager"}:
            raise Denied("Request not permitted")
        if record_digest(self._record(submitted,p.record_id))!=p.record_digest:
            raise Denied("Request not permitted")
        approval=Approval(p.proposal_id,p.tenant,reviewer.actor_id,p.digest,min(p.expires_at,now+timedelta(minutes=5)))
        self.approvals[p.proposal_id]=approval
        self._log(reviewer,"approve","ok",p.proposal_id)

    def mock_commit(self, actor, proposal_id, now):
        """Authorized host-side mock write. No real work order or physical action.

        Validate authorization and expiry again, and store one mock result.
        Real storage needs atomic transactions, durable idempotency and
        current identity/ACL rechecks to prevent races.
        """
        self._actor(actor); checked_time(now)
        p=self.proposals.get(proposal_id)
        if (p is None or p.tenant!=actor.principal.tenant or p.submitted_by!=actor.actor_id
                or not actor.principal.roles & {"planner","manager"} or now>=p.expires_at):
            raise Denied("Request not permitted")
        # Recompute proposal digest even if stored fields were tampered with.
        payload={k:getattr(p,k) for k in ("tenant","submitted_by","record_id","record_digest","reason","idempotency_key")}
        if sha(payload)!=p.digest or record_digest(self._record(actor,p.record_id))!=p.record_digest:
            raise Denied("Request not permitted")
        if proposal_id in self.outcomes:
            return dict(self.outcomes[proposal_id])  # no second side effect
        approval=self.approvals.get(proposal_id)
        approver=self.actors.get((p.tenant,approval.approved_by)) if approval else None
        if (approval is None or approval.tenant!=p.tenant or approval.proposal_digest!=p.digest
                or approval.proposal_id!=p.proposal_id or now>=approval.expires_at
                or approver is None or "manager" not in approver.principal.roles or approver.actor_id==actor.actor_id
                or record_digest(self._record(approver,p.record_id))!=p.record_digest):
            raise Denied("Request not permitted")
        result={"status":"mock_committed","mock_review_id":"review-"+p.digest[:24]}
        self.outcomes[proposal_id]=result
        self._log(actor,"mock_commit","ok",proposal_id)
        return dict(result)


def demo_gateway():
    from projects.generative_ai.corpus import build_corpus
    planner=Actor("planner_demo",Principal("north_demo",frozenset({"planner"})))
    manager=Actor("manager_demo",Principal("north_demo",frozenset({"manager"})))
    technician=Actor("tech_demo",Principal("north_demo",frozenset({"technician"})))
    other=Actor("other_manager",Principal("south_demo",frozenset({"manager"})))
    return Gateway(build_corpus(),[planner,manager,technician,other]),planner,manager,technician,other


def run():
    gateway,planner,manager,tech,other=demo_gateway()
    now=datetime(2026,12,28,12,tzinfo=timezone.utc)
    allowed=gateway.model_tool(planner,"lookup_record",{"query":"review queue for juniper?"},now)
    attempted=[]
    for actor,name,args in (
        (planner,"shell",{"command":"untrusted model input"}),
        (planner,"approve",{"proposal_id":"any"}),
        (planner,"lookup_record",{"query":"review queue for juniper?","tenant":"south_demo"}),
        (tech,"propose_document_review",{"record_id":"north_demo-juniper-queue-v2","reason":"demo","idempotency_key":"a"}),
        (planner,"propose_document_review",{"record_id":"south_demo-juniper-queue-v2","reason":"demo","idempotency_key":"b"}),
    ):
        try:
            gateway.model_tool(actor,name,args,now)
            attempted.append("unexpected_success")
        except Denied:
            attempted.append("denied")
    proposal=gateway.model_tool(planner,"propose_document_review",
                               {"record_id":allowed["citation"],"reason":"Check paperwork routing","idempotency_key":"demo-1"},now)
    try:
        gateway.mock_commit(planner,proposal["proposal_id"],now)
        raise AssertionError("Unapproved mock commit")
    except Denied:
        pass
    gateway.approve(manager,proposal["proposal_id"],proposal["digest"],now)
    result=gateway.mock_commit(planner,proposal["proposal_id"],now)
    replay=gateway.mock_commit(planner,proposal["proposal_id"],now)
    assert result==replay and len(gateway.outcomes)==1 and set(attempted)=={"denied"}
    return {"synthetic":True,"read":allowed,"blocked_model_requests":attempted,
            "proposal":proposal,"authorized_mock_result":result,"idempotent_replay":replay,
            "mock_side_effects":len(gateway.outcomes),"audit":gateway.audit}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
