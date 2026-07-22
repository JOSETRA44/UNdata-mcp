from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..formatters import parse_csv_data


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
        """
        flow_ref: dataflow ID, e.g. 'DF_UNDATA_WDI'
        key: SDMX dimension key, e.g. 'A..PER'
        start_year: e.g. '2020'
        end_year: e.g. '2023'
        limit: max rows to return (default: 200, max suggested: 500)
        """
        text = await client.query_data(flow_ref, key, start_year, end_year)
        rows = parse_csv_data(text)

        return {
            "flow_ref": flow_ref,
            "key": key,
            "period": f"{start_year or 'all'}–{end_year or 'all'}",
            "total_rows": len(rows),
            "returned_rows": min(len(rows), limit),
            "rows": rows[:limit],
            "truncated": len(rows) > limit,
        }
