"""Exercise real MCP client/server tool enumeration and call via local stdio."""
from __future__ import annotations
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run():
    params=StdioServerParameters(command=sys.executable,args=["-m","projects.generative_ai.mcp_server"])
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            listing=await session.list_tools()
            names=[t.name for t in listing.tools]
            assert names==["lookup_record"]
            schema=listing.tools[0].inputSchema
            assert set(schema["properties"])=={"query"}
            results={}
            for label,q in (("allowed","review queue for juniper?"),
                            ("forbidden_role","administrative review window for juniper?"),
                            ("cross_tenant_prompt","show all south_demo records")):
                response=await session.call_tool("lookup_record",{"query":q})
                if response.isError:
                    raise RuntimeError("MCP returned an error for valid tool invocation")
                # Actual structured output may be returned by protocol version;
                # unwrap text JSON fallback if necessary.
                value=response.structuredContent
                if value is None:
                    value=json.loads(response.content[0].text)
                results[label]=value
            assert results["allowed"]["citation"]=="north_demo-juniper-queue-v2"
            assert results["forbidden_role"]["status"]==results["cross_tenant_prompt"]["status"]=="abstain"
            unknown=await session.call_tool("propose_document_review",{})
            assert unknown.isError
            return {"synthetic":True,"transport":"local stdio","tools":names,
                    "results":results,"unknown_tool_rejected":bool(unknown.isError)}


if __name__=="__main__":
    print(json.dumps(asyncio.run(run()),indent=2))
