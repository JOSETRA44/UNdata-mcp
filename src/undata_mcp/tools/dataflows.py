from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..services import dataflows as dataflows_service


def register_dataflow_tools(mcp: FastMCP, client: UNdataClient) -> None:
    @mcp.tool(
        name="undata_list_dataflows",
        description=(
            "List all available UNdata SDMX dataflows (datasets). "
            "Returns dataset IDs, names, agencies, and descriptions. "
            "Use this first to discover what data is available, then use the 'id' "
            "in other tools like undata_get_wdi_data or undata_query."
        ),
    )
    async def undata_list_dataflows() -> dict:
        return await dataflows_service.list_dataflows(client)
