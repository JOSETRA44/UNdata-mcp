from mcp.server.fastmcp import FastMCP

from ..client import UNdataClient
from ..formatters import parse_csv_data, format_wdi_data, format_wdi_latest

_FLOW = "DF_UNDATA_WDI"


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
        """
        country: ISO-3 code, e.g. 'PER', 'USA', 'BRA'
        start_year: e.g. '2015' (optional)
        end_year: e.g. '2023' (optional)
        series_filter: list of WDI series codes to include, e.g. ['NY_GDP_PCAP_CD', 'SP_POP_TOTL']
        """
        key = f"A..{country.upper()}"
        text = await client.query_data(_FLOW, key, start_year, end_year)
        rows = parse_csv_data(text)
        result = format_wdi_data(rows, series_filter)
        result["country"] = country.upper()
        result["dataflow"] = _FLOW
        if not rows:
            result["note"] = f"No data returned for country='{country.upper()}'. Verify the ISO-3 code."
        return result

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
        """
        country: ISO-3 code
        year: specific year, e.g. '2022'. If omitted, queries the last 5 years and picks latest values.
        """
        if year:
            start, end = year, year
        else:
            end, start = "2023", "2019"

        key = f"A..{country.upper()}"
        text = await client.query_data(_FLOW, key, start, end)
        rows = parse_csv_data(text)
        latest = format_wdi_latest(rows)

        return {
            "country": country.upper(),
            "query_period": f"{start}–{end}",
            "indicators_available": len(latest),
            "indicators": latest,
            "note": "Each indicator shows the most recent value within the query period.",
        }

    @mcp.tool(
        name="undata_search_wdi_series",
        description=(
            "Search for WDI series codes by keyword to find what indicators are available. "
            "Use keywords like 'gdp', 'poverty', 'education', 'health', 'population', 'inflation'. "
            "Returns matching series codes and sample values. "
            "Use the series_code output in undata_get_wdi_data's series_filter parameter."
        ),
    )
    async def undata_search_wdi_series(
        keyword: str,
        country: str = "PER",
        year: str = "2022",
    ) -> dict:
        """
        keyword: search term, e.g. 'gdp', 'poverty', 'education'
        country: ISO-3 code to check availability (default: PER)
        year: year to verify data exists (default: 2022)
        """
        key = f"A..{country.upper()}"
        text = await client.query_data(_FLOW, key, year, year)
        rows = parse_csv_data(text)

        kw = keyword.lower()
        matches = []
        seen: set[str] = set()

        for row in rows:
            series = row.get("SERIES", "")
            if series in seen:
                continue
            readable = series.replace("_", " ").lower()
            if kw in readable or kw in series.lower():
                seen.add(series)
                matches.append({
                    "series_code": series,
                    "readable_name": series.replace("_", " ").title(),
                    "sample_value": row.get("OBS_VALUE"),
                    "year": row.get("TIME_PERIOD", year),
                })

        return {
            "keyword": keyword,
            "country_checked": country.upper(),
            "matches_found": len(matches),
            "series": matches,
            "usage": "Pass series_code values to the series_filter param of undata_get_wdi_data.",
        }
