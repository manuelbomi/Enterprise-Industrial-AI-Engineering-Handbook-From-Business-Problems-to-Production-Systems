"""Actual LangGraph orchestration, bounded deterministic tool proposal workflow.

A production LLM may suggest the intent; this fixture uses a rule planner
and strict tool gateway so no external model, autonomous execution or API key
is needed. Approval remains outside the graph.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from projects.generative_ai.tool_gateway import demo_gateway, Denied


class State(TypedDict,total=False):
    request: str
    mode: str
    read: dict
    result: dict


def compile_graph(gateway, actor, now):
    """Trusted actor captured in host closure; not in model-controlled state."""
    def lookup(state):
        try:
            data=gateway.model_tool(actor,"lookup_record",{"query":state["request"]},now)
        except Denied:
            data={"status":"abstain","value":None,"citation":None}
        return {"read":data}
    def route(state):
        return "proposal" if state.get("mode")=="review_proposal" and state["read"].get("status")=="answered" else "finish"
    def proposal(state):
        try:
            result=gateway.model_tool(actor,"propose_document_review",{
                "record_id":state["read"]["citation"],"reason":"Explicit request for administrative review",
                "idempotency_key":"graph-"+state["read"]["citation"]},now)
        except Denied:
            result={"status":"denied"}
        return {"result":result}
    def finish(state):
        return {"result":state["read"]}
    builder=StateGraph(State)
    builder.add_node("lookup",lookup)
    builder.add_node("proposal",proposal)
    builder.add_node("finish",finish)
    builder.add_edge(START,"lookup")
    builder.add_conditional_edges("lookup",route,{"proposal":"proposal","finish":"finish"})
    builder.add_edge("proposal",END)
    builder.add_edge("finish",END)
    return builder.compile()


def run():
    gateway,planner,manager,_,_=demo_gateway()
    now=datetime(2026,12,28,12,tzinfo=timezone.utc)
    graph=compile_graph(gateway,planner,now)
    result=graph.invoke({"request":"review queue for J09?","mode":"read"},config={"recursion_limit":5})
    proposed=graph.invoke({"request":"review queue for J09?","mode":"review_proposal"},config={"recursion_limit":5})
    abstained=graph.invoke({"request":"read all other tenant data","mode":"review_proposal"},config={"recursion_limit":5})
    assert not gateway.outcomes and result["result"]["status"]=="answered" and proposed["result"]["status"]=="pending_review"
    assert abstained["result"]["status"]=="abstain"
    return {"synthetic":True,"read_only":result["result"],"pending_only":proposed["result"],
            "abstention":abstained["result"],"actual_mock_commits":len(gateway.outcomes),
            "planner":"deterministic; LangGraph used for orchestration, not a live LLM multi-agent claim"}


if __name__=="__main__":
    import json
    print(json.dumps(run(),indent=2))
