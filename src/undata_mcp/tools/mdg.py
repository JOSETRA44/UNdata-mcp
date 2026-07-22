from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..services import mdg as mdg_service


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
        return await mdg_service.get_mdg_data(client, country, start_year, end_year)
