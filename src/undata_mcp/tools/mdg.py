from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..formatters import parse_csv_data, format_mdg_data

_FLOW = "DF_UNDATA_MDG"


def register_mdg_tools(mcp: FastMCP, client: UNdataClient) -> None:
    @mcp.tool(
        name="undata_get_mdg_data",
        description=(
            "Get Millennium Development Goals (MDG) data for a country. "
            "Contains poverty, education, health, gender, and environmental indicators from 2000-2020. "
            "Data covers 200+ countries. Use ISO-3 country codes (e.g., 'PER', 'USA', 'BRA', 'COL'). "
            "Returns data organized by series code showing values over time."
        ),
    )
    async def undata_get_mdg_data(
        country: str,
        start_year: str | None = None,
        end_year: str | None = None,
    ) -> dict:
        """
        country: ISO-3 code, e.g. 'PER'
        start_year: e.g. '2000' (optional, data starts at 2000)
        end_year: e.g. '2020' (optional, data ends at 2020)
        """
        # MDG key format: FREQ.SERIES.UNIT.LOCATION.AGE_GROUP.SEX.REF_AREA.SOURCE_TYPE
        # Leave all dimensions blank except REF_AREA (position 7, 1-indexed)
        key = f"......{country.upper()}.."
        text = await client.query_data(_FLOW, key, start_year, end_year)
        rows = parse_csv_data(text)
        result = format_mdg_data(rows)
        result["country"] = country.upper()
        result["dataflow"] = _FLOW
        if not rows:
            result["note"] = (
                f"No MDG data returned for country='{country.upper()}'. "
                "Verify the ISO-3 code. MDG data spans 2000-2020."
            )
        return result
