"""Offset-preserving, per-document chunking; exact source integrity example."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re

from projects.generative_ai.corpus import build_corpus, eligible, Principal


@dataclass(frozen=True)
class Chunk:
    source_id: str
    tenant: str
    roles: frozenset[str]
    start: int
    end: int
    text: str
    chunk_id: str


def chunks_for(docs, principal, *, max_words=8, overlap=3):
    """Use whitespace spans for exposition; real tokenizers budget tokens.

    Never concatenate different sources or security scopes into one chunk.
    Keep exact original offsets so citations can be checked after retrieval.
    """
    if type(max_words)!=int or type(overlap)!=int or not 0<=overlap<max_words:
        raise ValueError("Require 0 <= overlap < max_words")
    result=[]
    for doc in eligible(docs,principal):
        spans=list(re.finditer(r"\S+",doc.text))
        for offset in range(0,len(spans),max_words-overlap):
            start=spans[offset].start()
            stop=min(offset+max_words,len(spans))
            end=spans[stop-1].end()
            fragment=doc.text[start:end]
            key=sha256(json.dumps([doc.doc_id,start,end,fragment],ensure_ascii=False).encode()).hexdigest()
            result.append(Chunk(doc.doc_id,doc.tenant,doc.roles,start,end,fragment,key))
            if stop==len(spans):
                break
    return result


def run():
    principal=Principal("north_demo",frozenset({"planner"}))
    record=next(d for d in build_corpus() if d.doc_id=="north_demo-juniper-queue-v2")
    # A synthetic fact crosses an 8-word boundary. Exact-text retrieval may
    # miss it without overlap. Production experiments tune chunking on holdouts.
    record=replace(record,text="This document describes only administrative queue routing. Verified field: north-j09-desk for this record.")
    needle="Verified field: north-j09-desk"
    results={}
    for overlap in (0,3):
        chunks=chunks_for([record],principal,max_words=8,overlap=overlap)
        assert all(record.text[c.start:c.end]==c.text for c in chunks)
        results[str(overlap)]={"chunks":len(chunks),"contains_complete_fact":any(needle in c.text for c in chunks)}
    assert not results["0"]["contains_complete_fact"] and results["3"]["contains_complete_fact"]
    return {"synthetic":True,"max_words":8,"overlap_comparison":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
