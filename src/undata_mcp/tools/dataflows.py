from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..formatters import format_dataflows

_DESCRIPTIONS: dict[str, str] = {
    "DF_UNDATA_WDI": "World Development Indicators — 154 economic/social series, 260 countries (World Bank)",
    "DF_UNDATA_MDG": "Millennium Development Goals — 94 series, 200+ countries, 2000-2020 (IAEG)",
    "DF_SDG_GLH": "SDG Harmonized Global indicators (IAEG-SDGs)",
    "DF_UNDATA_COUNTRYDATA": "Comprehensive UN country statistics (UNSD)",
    "DF_UNDATA_ENERGY": "Energy Statistics — production and consumption by commodity (UNSD)",
    "DF_UNData_EnergyBalance": "Energy Balance — supply and use by commodity (UNSD)",
    "DF_UNData_UNFCC": "Greenhouse Gas Emissions — UNFCCC data",
    "DF_UNData_UIS": "Education Statistics — UNESCO Institute for Statistics",
}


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
        raw = await client.get_dataflows()
        flows = format_dataflows(raw)
        for f in flows:
            f["description"] = _DESCRIPTIONS.get(f["id"], "")
        return {
            "total": len(flows),
            "dataflows": flows,
            "recommended": [
                {
                    "id": "DF_UNDATA_WDI",
                    "tool": "undata_get_wdi_data",
                    "note": "Best for economic/social country comparisons",
                },
                {
                    "id": "DF_UNDATA_MDG",
                    "tool": "undata_get_mdg_data",
                    "note": "Best for development goals progress analysis",
                },
            ],
        }
