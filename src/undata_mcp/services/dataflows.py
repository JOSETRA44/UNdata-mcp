"""Dataflow discovery service."""

from __future__ import annotations

from ..client import UNdataClient
from ..formatters import format_dataflows
from ..registry import DATAFLOWS


async def list_dataflows(client: UNdataClient) -> dict:
    """List all available UNdata dataflows with descriptions."""
    raw = await client.get_dataflows()
    flows = format_dataflows(raw)
    # Enrich with curated descriptions from the registry where we have them.
    for f in flows:
        spec = DATAFLOWS.get(f["id"])
        if spec and spec.description:
            f["description"] = spec.description
        else:
            f.setdefault("description", "")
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
