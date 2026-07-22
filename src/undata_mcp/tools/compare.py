from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..services import compare as compare_service


def register_compare_tools(mcp: FastMCP, client: UNdataClient) -> None:
    @mcp.tool(
        name="undata_compare_countries",
        description=(
            "Compare World Development Indicators across several countries at once. "
            "Use ISO-3 codes (e.g., ['PER', 'COL', 'BRA']). "
            "Optionally restrict to specific WDI series codes and a year range. "
            "Returns a comparison organized by series → country → year, ideal for "
            "comparative analysis across countries."
        ),
    )
    async def undata_compare_countries(
        countries: list[str],
        series: list[str] | None = None,
        start_year: str | None = None,
        end_year: str | None = None,
    ) -> dict:
        return await compare_service.compare_countries(
            client, countries, series, start_year, end_year
        )
