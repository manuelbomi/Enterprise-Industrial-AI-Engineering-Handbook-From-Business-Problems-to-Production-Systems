"""Read-only MCP stdio server for a FIXED synthetic session.

Only a local subprocess transport is used. Do not expose this server as a
multi-tenant HTTP service: there is no production OAuth or user identity here.
"""
from __future__ import annotations

from dataclasses import asdict
from mcp.server.fastmcp import FastMCP
from projects.generative_ai.corpus import build_corpus, Principal
from projects.generative_ai.rag import answer

server=FastMCP("handbook-synthetic-lookup")
# Host-selected demo principal; no tenant or role parameter in tool schema.
principal=Principal("north_demo",frozenset({"technician"}))
docs=build_corpus()


@server.tool()
def lookup_record(query: str) -> dict:
    """Return one verified administrative field or abstain for this fixed session."""
    return asdict(answer(query,docs,principal,method="metadata"))


if __name__=="__main__":
    server.run(transport="stdio")
