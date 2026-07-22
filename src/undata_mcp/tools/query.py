from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..services import query as query_service


def register_query_tools(mcp: FastMCP, client: UNdataClient) -> None:
    @mcp.tool(
        name="undata_query",
        description=(
            "Generic SDMX query for any UNdata dataflow. "
            "Use when the specific WDI or MDG tools don't cover your dataflow. "
            "The key is an SDMX dimension key: dimensions separated by dots, blank means 'all values'. "
            "Examples: "
            "WDI all Peru annual: flow_ref='DF_UNDATA_WDI', key='A..PER'. "
            "MDG all Peru: flow_ref='DF_UNDATA_MDG', key='......PER..'. "
            "WDI all countries one year: flow_ref='DF_UNDATA_WDI', key='A..', start_year='2022', end_year='2022'. "
            "Returns raw parsed rows (limit to avoid huge responses)."
        ),
    )
    async def undata_query(
        flow_ref: str,
        key: str,
        start_year: str | None = None,
        end_year: str | None = None,
        limit: int = 200,
    ) -> dict:
        return await query_service.run_query(
            client, flow_ref, key, start_year, end_year, limit
        )
