"""Service-layer tests.

The service layer is where the CLI and MCP share logic, so it's the highest-value
place to test. A ``FakeClient`` stands in for network I/O: it records the SDMX
keys the services build and returns canned CSV/JSON.
"""

import anyio
import pytest

from undata_mcp.services import compare as compare_service
from undata_mcp.services import dataflows as dataflows_service
from undata_mcp.services import mdg as mdg_service
from undata_mcp.services import query as query_service
from undata_mcp.services import wdi as wdi_service

_WDI_CSV = """DATAFLOW,FREQ,SERIES,REF_AREA,TIME_PERIOD,OBS_VALUE,UNIT_MULT
WB:DF_UNDATA_WDI(1.6),A,NY_GDP_PCAP_CD,PER,2020,6027.11,0
WB:DF_UNDATA_WDI(1.6),A,NY_GDP_PCAP_CD,PER,2022,6814.35,0
WB:DF_UNDATA_WDI(1.6),A,SI_POV_GINI,PER,2022,40.2,0"""

_MDG_CSV = """DATAFLOW,FREQ,SERIES,UNIT,LOCATION,AGE_GROUP,SEX,REF_AREA,SOURCE_TYPE,TIME_PERIOD,OBS_VALUE
IAEG:DF_UNDATA_MDG(1.2),A,1_1,_T,_T,_T,_T,PER,_T,2015,10.5"""

_DATAFLOWS_JSON = {
    "references": {
        "urn:x=WB:DF_UNDATA_WDI(1.6)": {
            "id": "DF_UNDATA_WDI",
            "name": "World Development Indicators",
            "agencyID": "WB",
            "version": "1.6",
        }
    }
}


class FakeClient:
    """Records the SDMX keys requested and returns a preset CSV per (flow)."""

    def __init__(self, csv_by_flow=None, dataflows_json=None):
        self._csv_by_flow = csv_by_flow or {}
        self._dataflows_json = dataflows_json or {"references": {}}
        self.calls: list[tuple] = []

    async def query_data(self, flow_ref, key, start=None, end=None):
        self.calls.append((flow_ref, key, start, end))
        return self._csv_by_flow.get(flow_ref, "")

    async def get_dataflows(self):
        return self._dataflows_json


class TestWdiService:
    def test_builds_expected_key(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        anyio.run(wdi_service.get_wdi_data, client, "per")
        assert client.calls[0][:2] == ("DF_UNDATA_WDI", "A..PER")

    def test_pivots_data(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(wdi_service.get_wdi_data, client, "PER")
        assert result["country"] == "PER"
        assert result["by_country"]["PER"]["NY_GDP_PCAP_CD"]["2022"] == pytest.approx(6814.35)

    def test_empty_adds_note(self):
        client = FakeClient({})  # returns "" for the flow
        result = anyio.run(wdi_service.get_wdi_data, client, "ZZZ")
        assert "note" in result

    def test_search_matches_keyword(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(wdi_service.search_wdi_series, client, "pov")
        # SI_POV_GINI contains "pov"
        codes = {m["series_code"] for m in result["series"]}
        assert "SI_POV_GINI" in codes

    def test_profile_latest(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(wdi_service.get_country_profile, client, "PER")
        assert result["indicators"]["NY_GDP_PCAP_CD"]["PER"]["year"] == "2022"


class TestMdgService:
    def test_builds_original_key(self):
        client = FakeClient({"DF_UNDATA_MDG": _MDG_CSV})
        anyio.run(mdg_service.get_mdg_data, client, "PER")
        assert client.calls[0][:2] == ("DF_UNDATA_MDG", "......PER..")

    def test_pivots_series(self):
        client = FakeClient({"DF_UNDATA_MDG": _MDG_CSV})
        result = anyio.run(mdg_service.get_mdg_data, client, "PER")
        assert "1_1" in result["by_series"]


class TestQueryService:
    def test_resolves_alias(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(query_service.run_query, client, "wdi", "A..PER")
        # alias 'wdi' resolves to the full id
        assert result["flow_ref"] == "DF_UNDATA_WDI"
        assert result["total_rows"] == 3

    def test_limit_truncates(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(
            query_service.run_query, client, "DF_UNDATA_WDI", "A..PER", None, None, 2
        )
        assert result["returned_rows"] == 2
        assert result["truncated"] is True


class TestCompareService:
    def test_queries_each_country(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(
            compare_service.compare_countries, client, ["PER", "COL"], None, None, None
        )
        keys = {c[1] for c in client.calls}
        assert "A..PER" in keys and "A..COL" in keys
        assert result["countries"] == ["PER", "COL"]

    def test_series_filter(self):
        client = FakeClient({"DF_UNDATA_WDI": _WDI_CSV})
        result = anyio.run(
            compare_service.compare_countries,
            client,
            ["PER"],
            ["NY_GDP_PCAP_CD"],
            None,
            None,
        )
        assert set(result["comparison"].keys()) == {"NY_GDP_PCAP_CD"}


class TestDataflowsService:
    def test_enriches_description(self):
        client = FakeClient(dataflows_json=_DATAFLOWS_JSON)
        result = anyio.run(dataflows_service.list_dataflows, client)
        wdi = next(f for f in result["dataflows"] if f["id"] == "DF_UNDATA_WDI")
        assert "World Development Indicators" in wdi["description"]
