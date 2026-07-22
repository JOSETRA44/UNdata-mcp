"""Millennium Development Goals services."""

from __future__ import annotations

from ..client import UNdataClient
from ..formatters import format_mdg_data, parse_csv_data
from ..registry import DATAFLOWS, build_key

_SPEC = DATAFLOWS["DF_UNDATA_MDG"]
_FLOW = _SPEC.id


async def get_mdg_data(
    client: UNdataClient,
    country: str,
    start_year: str | None = None,
    end_year: str | None = None,
) -> dict:
    """MDG series for a country over time."""
    key = build_key(_SPEC, ref_area=country)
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
