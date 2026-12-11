from mcp.server.fastmcp import FastMCP

from ..prompt_templates import compare_countries as _compare_countries
from ..prompt_templates import country_economic_analysis as _country_economic_analysis
from ..prompt_templates import development_goals_progress as _development_goals_progress


def register_prompts(mcp: FastMCP) -> None:
    @mcp.prompt(
        name="country_economic_analysis",
        description="Comprehensive economic and social analysis of a country using UNdata WDI indicators",
    )
    async def country_economic_analysis(country: str, year: str = "2022") -> str:
        return _country_economic_analysis(country, year)

    @mcp.prompt(
        name="development_goals_progress",
        description="Analyze a country's progress on Millennium Development Goals (MDG) using UNdata",
    )
    async def development_goals_progress(country: str) -> str:
        return _development_goals_progress(country)

    @mcp.prompt(
        name="compare_countries",
        description="Compare multiple countries on WDI development indicators",
    )
    async def compare_countries(
        countries: str,
        focus: str = "gdp poverty health education",
    ) -> str:
        return _compare_countries(countries, focus)
