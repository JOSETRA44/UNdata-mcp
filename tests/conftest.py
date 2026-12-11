"""Shared fixtures: a real ``UNdataClient`` wired to a scripted HTTP transport.

The scripted responses reproduce what the live UNdata API returned when probed
on 2026-12-11 (status codes and bodies), so the client's error handling is
tested against real behaviour without touching the network.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from undata_mcp.cache import MemoryCache
from undata_mcp.client import UNdataClient
from undata_mcp.config import UNdataSettings

# Bodies observed on the live API.
SERVER_ERROR_BODY = "Error executing generated SQL and populating SDMX model"
NO_RECORDS_BODY = "NoRecordsFound"
SHORT_KEY_BODY = "Not enough key values in query, expecting 4 got 3"
UNKNOWN_FLOW_BODY = "Could not find Dataflow and/or DSD related with this data request"

WDI_CSV = """DATAFLOW,FREQ,SERIES,REF_AREA,TIME_PERIOD,OBS_VALUE,UNIT_MULT
WB:DF_UNDATA_WDI(1.0),A,NY_GDP_PCAP_CD,PER,2022,6814.35,0
WB:DF_UNDATA_WDI(1.0),A,SE_PRM_ENRR,PER,2022,110.2,0
WB:DF_UNDATA_WDI(1.0),A,FP_CPI_TOTL_ZG,PER,2022,7.9,0
WB:DF_UNDATA_WDI(1.0),A,SH_DYN_MORT,PER,2022,14.6,0
"""

Responder = Callable[[httpx.Request], httpx.Response]


class ScriptedTransport(httpx.MockTransport):
    """MockTransport that also records every request it receives."""

    def __init__(self, responder: Responder) -> None:
        self.requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            return responder(request)

        super().__init__(handler)


def make_settings(**overrides) -> UNdataSettings:
    values = {
        "UNDATA_BASE_URL": "https://data.un.org/ws/rest",
        "UNDATA_CACHE_TTL": 600,
        "UNDATA_MAX_RETRIES": 2,
        "UNDATA_CACHE_BACKEND": "memory",
    }
    values.update(overrides)
    return UNdataSettings(_env_file=None, **values)


@pytest.fixture
def make_client():
    """Build ``(client, transport)`` from a responder function."""

    def _make(responder: Responder, **settings) -> tuple[UNdataClient, ScriptedTransport]:
        transport = ScriptedTransport(responder)
        client = UNdataClient(make_settings(**settings), MemoryCache(), transport=transport)
        return client, transport

    return _make


@pytest.fixture(autouse=True)
def no_backoff_sleep(monkeypatch):
    """Retries back off with asyncio.sleep; make it instant in tests."""

    async def _instant(_seconds: float) -> None:
        return None

    monkeypatch.setattr("undata_mcp.client.asyncio.sleep", _instant)
