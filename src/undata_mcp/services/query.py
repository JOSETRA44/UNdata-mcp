"""Generic SDMX query service."""

from __future__ import annotations

from ..client import UNdataClient
from ..formatters import parse_csv_data
from ..registry import resolve


async def run_query(
    client: UNdataClient,
    flow_ref: str,
    key: str,
    start_year: str | None = None,
    end_year: str | None = None,
    limit: int = 200,
) -> dict:
    """Run a raw SDMX query against any dataflow and return parsed rows.

    ``flow_ref`` may be a full dataflow id or a registered alias (e.g. 'wdi').
    """
    spec = resolve(flow_ref)
    resolved_flow = spec.id if spec else flow_ref

    text = await client.query_data(resolved_flow, key, start_year, end_year)
    rows = parse_csv_data(text)

    result = {
        "flow_ref": resolved_flow,
        "key": key,
        "period": f"{start_year or 'all'}–{end_year or 'all'}",
        "total_rows": len(rows),
        "returned_rows": min(len(rows), limit),
        "rows": rows[:limit],
        "truncated": len(rows) > limit,
    }
    if not rows:
        result["note"] = (
            "No observations matched this key and period "
            "(UNdata answered 'NoRecordsFound')."
        )
    return result
