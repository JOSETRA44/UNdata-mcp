from contextlib import asynccontextmanager

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .client import UNdataClient
from .config import get_settings
from .prompts.analysis import register_prompts
from .resources.guides import register_resources
from .tools.compare import register_compare_tools
from .tools.dataflows import register_dataflow_tools
from .tools.mdg import register_mdg_tools
from .tools.query import register_query_tools
from .tools.wdi import register_wdi_tools


def create_app() -> FastMCP:
    settings = get_settings()
    # The MCP server is long-lived, so an in-memory cache is ideal.
    client = UNdataClient.from_settings(settings)

    @asynccontextmanager
    async def lifespan(app):
        async with client:
            yield

    mcp = FastMCP("UNdata Statistics", lifespan=lifespan)

    register_dataflow_tools(mcp, client)
    register_wdi_tools(mcp, client)
    register_mdg_tools(mcp, client)
    register_query_tools(mcp, client)
    register_compare_tools(mcp, client)
    register_prompts(mcp)
    register_resources(mcp)

    return mcp


def main() -> None:
    load_dotenv()
    create_app().run(transport="stdio")
