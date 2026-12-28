"""Scoped entity graph retrieval for a relationship question.

This is a small deterministic knowledge graph built from trusted record
metadata, not the branded Microsoft GraphRAG summarization pipeline.
"""
from __future__ import annotations
from collections import defaultdict
from projects.generative_ai.corpus import FAMILIES, FIELDS, eligible, quote_value, build_corpus, Principal, AS_OF


def graph(docs,principal,as_of=AS_OF):
    records={d.doc_id:d for d in eligible(docs,principal,as_of) if quote_value(d) is not None}
    edges=defaultdict(list)
    for doc in records.values():
        # Scoped entity -> typed field node -> approved versioned record.
        family=("family",doc.family); field=("field",doc.family,doc.field)
        if field not in edges[family]:
            edges[family].append(field)
        edges[field].append(("record",doc.doc_id))
    return edges,records


def related(docs,principal,families,field,as_of=AS_OF):
    """Two-hop lookup with explicit requested field/asset, no open graph query.

    No alternate tenant identifier can be submitted in the graph query.
    Empty authorized results are indistinguishable from absent records.
    """
    if (not isinstance(families,(list,tuple)) or not 1<=len(families)<=4 or
            len(set(families))!=len(families) or any(f not in {v[0] for v in FAMILIES} for f in families)
            or field not in FIELDS):
        raise ValueError("Unsupported graph query")
    edges,records=graph(docs,principal,as_of)
    result=[]
    for fam in families:
        pivot=("field",fam,field)
        if pivot not in edges.get(("family",fam),[]):
            continue
        for _,doc_id in edges[pivot]:
            d=records[doc_id]
            result.append({"family":fam,"field":field,"value":quote_value(d),"citation":doc_id,
                           "path":[list(("family",fam)),list(pivot),["record",doc_id]]})
    return result


def run():
    docs=build_corpus()
    planner=Principal("north_demo",frozenset({"planner"}))
    tech=Principal("north_demo",frozenset({"technician"}))
    return {"synthetic":True,"planner_queue_comparison":related(docs,planner,["juniper","willow"],"queue"),
            "planner_review_windows":related(docs,planner,["juniper","willow"],"window"),
            "technician_restricted_windows":related(docs,tech,["juniper","willow"],"window"),
            "method":"metadata graph traversal; not model-generated graph facts"}


if __name__=="__main__":
    import json
    print(json.dumps(run(),indent=2))
