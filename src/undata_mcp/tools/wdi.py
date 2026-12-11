from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..services import wdi as wdi_service


def register_wdi_tools(mcp: FastMCP, client: UNdataClient) -> None:
    @mcp.tool(
        name="undata_get_wdi_data",
        description=(
            "Get World Development Indicators (WDI) data from UNdata. "
            "Returns economic and social indicators for a country across years. "
            "Use ISO-3 country codes (e.g., 'PER' for Peru, 'USA', 'BRA', 'COL', 'CHN'). "
            "Optionally filter by specific series codes or year range. "
            "Returns data organized by series → year → value."
        ),
    )
    async def undata_get_wdi_data(
        country: str,
        start_year: str | None = None,
        end_year: str | None = None,
        series_filter: list[str] | None = None,
    ) -> dict:
        return await wdi_service.get_wdi_data(
            client, country, start_year, end_year, series_filter
        )

    @mcp.tool(
        name="undata_get_country_profile",
        description=(
            "Get a comprehensive economic and social snapshot for a country using WDI. "
            "Returns the latest available value for each indicator in the requested period. "
            "Useful for a quick overview of a country's development status. "
            "Use ISO-3 country codes (e.g., 'PER', 'USA', 'BRA')."
        ),
    )
    async def undata_get_country_profile(
        country: str,
        year: str | None = None,
    ) -> dict:
        return await wdi_service.get_country_profile(client, country, year)

    @mcp.tool(
        name="undata_search_wdi_series",
        description=(
            "Search for WDI series codes by keyword to find what indicators are available. "
            "Use keywords like 'gdp', 'poverty', 'education', 'health', 'population', 'inflation'. "
            "Matches the series code and, for the common series listed in the "
            "undata://wdi-series-catalog resource, their name and topic. "
            "Returns matching series codes and sample values. "
            "Use the series_code output in undata_get_wdi_data's series_filter parameter."
        ),
    )
    async def undata_search_wdi_series(
        keyword: str,
        country: str = "PER",
        year: str = "2022",
    ) -> dict:
        return await wdi_service.search_wdi_series(client, keyword, country, year)
