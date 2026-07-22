"""World Development Indicators services."""

from __future__ import annotations

from ..client import UNdataClient
from ..formatters import format_wdi_data, format_wdi_latest, parse_csv_data
from ..registry import DATAFLOWS, build_key

_SPEC = DATAFLOWS["DF_UNDATA_WDI"]
_FLOW = _SPEC.id


async def get_wdi_data(
    client: UNdataClient,
    country: str,
    start_year: str | None = None,
    end_year: str | None = None,
    series_filter: list[str] | None = None,
) -> dict:
    """WDI series for a country, pivoted by series → year → value."""
    key = build_key(_SPEC, ref_area=country)
    text = await client.query_data(_FLOW, key, start_year, end_year)
    rows = parse_csv_data(text)
    result = format_wdi_data(rows, series_filter)
    result["country"] = country.upper()
    result["dataflow"] = _FLOW
    if not rows:
        result["note"] = (
            f"No data returned for country='{country.upper()}'. "
            "Verify the ISO-3 code."
        )
    return result


async def get_country_profile(
    client: UNdataClient,
    country: str,
    year: str | None = None,
) -> dict:
    """Latest available value for each WDI indicator within a period."""
    if year:
        start, end = year, year
    else:
        end, start = "2023", "2019"

    key = build_key(_SPEC, ref_area=country)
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


async def search_wdi_series(
    client: UNdataClient,
    keyword: str,
    country: str = "PER",
    year: str = "2022",
) -> dict:
    """Find WDI series codes whose name matches ``keyword``."""
    key = build_key(_SPEC, ref_area=country)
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
            matches.append(
                {
                    "series_code": series,
                    "readable_name": series.replace("_", " ").title(),
                    "sample_value": row.get("OBS_VALUE"),
                    "year": row.get("TIME_PERIOD", year),
                }
            )

    return {
        "keyword": keyword,
        "country_checked": country.upper(),
        "matches_found": len(matches),
        "series": matches,
        "usage": "Pass series_code values to the series_filter param of undata_get_wdi_data.",
    }
