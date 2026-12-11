"""World Development Indicators services."""

from __future__ import annotations

import datetime as _dt

from ..client import UNdataClient
from ..formatters import format_wdi_data, format_wdi_latest, parse_csv_data
from ..reference import WDI_SERIES_NAMES, WDI_SERIES_TOPICS
from ..registry import DATAFLOWS, build_key

_SPEC = DATAFLOWS["DF_UNDATA_WDI"]
_FLOW = _SPEC.id

# Width of the default "latest snapshot" window used by get_country_profile.
PROFILE_WINDOW_YEARS = 5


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
    *,
    today: _dt.date | None = None,
) -> dict:
    """Latest available value for each WDI indicator within a period.

    Without ``year`` the period is the last ``PROFILE_WINDOW_YEARS`` calendar
    years up to the current one. (It used to be hard-coded to 2019-2023, which
    silently froze the "latest" snapshot in time.)
    """
    if year:
        start, end = year, year
    else:
        current = (today or _dt.date.today()).year
        start, end = str(current - PROFILE_WINDOW_YEARS + 1), str(current)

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
    """Find WDI series available for ``country`` in ``year`` matching ``keyword``.

    The keyword is matched against the series code and, for series in the
    curated catalog (``reference.WDI_CATALOG``), their name and topic. An empty
    keyword lists every series returned.
    """
    key = build_key(_SPEC, ref_area=country)
    text = await client.query_data(_FLOW, key, year, year)
    rows = parse_csv_data(text)

    kw = keyword.strip().lower()
    matches = []
    seen: set[str] = set()

    for row in rows:
        series = row.get("SERIES", "")
        if series in seen:
            continue
        name = WDI_SERIES_NAMES.get(series)
        topic = WDI_SERIES_TOPICS.get(series, "")
        # Match the code, its readable form and, for curated series, the
        # human-readable name and topic. Codes alone never contain words
        # like "education" or "inflation" (SE_PRM_ENRR, FP_CPI_TOTL_ZG).
        haystack = " ".join(
            [series, series.replace("_", " "), name or "", topic]
        ).lower()
        if kw in haystack:
            seen.add(series)
            matches.append(
                {
                    "series_code": series,
                    "readable_name": name or series.replace("_", " ").title(),
                    "topic": topic,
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
