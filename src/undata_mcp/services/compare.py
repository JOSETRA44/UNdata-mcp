"""Batch multi-country comparison service.

Runs one WDI query per country concurrently, then reshapes into a
series → country → year structure that maps directly onto a comparative table
or a wide CSV/Parquet export for analysis pipelines.
"""

from __future__ import annotations

import anyio

from ..client import UNdataClient
from ..formatters import parse_csv_data
from ..registry import DATAFLOWS, build_key

_SPEC = DATAFLOWS["DF_UNDATA_WDI"]
_FLOW = _SPEC.id


async def compare_countries(
    client: UNdataClient,
    countries: list[str],
    series: list[str] | None = None,
    start_year: str | None = None,
    end_year: str | None = None,
) -> dict:
    """Compare WDI indicators across several countries.

    Returns ``comparison[series][country][year] = value``. If ``series`` is
    given, only those codes are kept; otherwise every series returned is kept.
    """
    codes = [c.upper() for c in countries]
    rows_by_country: dict[str, list[dict]] = {}

    async def fetch(country: str) -> None:
        key = build_key(_SPEC, ref_area=country)
        text = await client.query_data(_FLOW, key, start_year, end_year)
        rows_by_country[country] = parse_csv_data(text)

    # Fan out one request per country; the shared client's connection pool and
    # cache make this cheap and safe to run concurrently.
    async with anyio.create_task_group() as tg:
        for country in codes:
            tg.start_soon(fetch, country)

    wanted = set(series) if series else None
    comparison: dict[str, dict[str, dict[str, float | None]]] = {}
    years: set[str] = set()

    for country in codes:
        for row in rows_by_country.get(country, []):
            code = row.get("SERIES", "")
            if wanted and code not in wanted:
                continue
            year = row.get("TIME_PERIOD", "")
            years.add(year)
            comparison.setdefault(code, {}).setdefault(country, {})[year] = row.get(
                "OBS_VALUE"
            )

    return {
        "countries": codes,
        "series_requested": series or "all",
        "period": f"{start_year or 'all'}–{end_year or 'all'}",
        "series_count": len(comparison),
        "years_available": sorted(y for y in years if y),
        "comparison": comparison,
    }
