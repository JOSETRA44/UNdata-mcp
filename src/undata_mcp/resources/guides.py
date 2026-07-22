from mcp.server.fastmcp import FastMCP

from ..reference import API_GUIDE, COUNTRY_CODES, WDI_SERIES


def register_resources(mcp: FastMCP) -> None:
    @mcp.resource(
        uri="undata://api-guide",
        name="UNdata API Guide",
        description="SDMX REST API guide: endpoints, key formats, dataflows, and known limitations",
        mime_type="text/markdown",
    )
    async def api_guide() -> str:
        return API_GUIDE

    @mcp.resource(
        uri="undata://country-codes",
        name="Country Codes",
        description="ISO-3 alpha country codes used in UNdata WDI and MDG dataflows",
        mime_type="text/plain",
    )
    async def country_codes() -> str:
        return COUNTRY_CODES

    @mcp.resource(
        uri="undata://wdi-series-catalog",
        name="WDI Series Catalog",
        description="Common WDI series codes grouped by topic (economic, poverty, health, education, etc.)",
        mime_type="text/plain",
    )
    async def wdi_series_catalog() -> str:
        return WDI_SERIES
