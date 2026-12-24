"""Contract checks against the real UNdata API (opt-in: ``pytest -m live``).

They catch drift between the local registry and what UNdata actually serves:
a dataflow being removed or a dimension being added or reordered (which
breaks positional SDMX keys), and check that the package's own client can make
several data requests in a row. They run on a schedule in CI
(.github/workflows/live-api.yml), not on every push, so an outage on the
UNdata side does not block pull requests.

Data checks use the Energy dataset: on 2026-12-11 UNdata answered HTTP 500 to
every WDI and MDG data request, while Energy kept answering.
"""

import xml.etree.ElementTree as ET

import anyio
import httpx
import pytest

from undata_mcp.client import UNdataClient, cookie_free_jar
from undata_mcp.config import UNdataSettings
from undata_mcp.registry import DATAFLOWS
from undata_mcp.services import query as query_service

pytestmark = pytest.mark.live

SETTINGS = UNdataSettings(_env_file=None, UNDATA_TIMEOUT=60, UNDATA_MAX_RETRIES=1)


@pytest.fixture(scope="module")
def http():
    # Same cookie policy as UNdataClient: a stored affinity cookie makes UNdata
    # hang on the next request.
    with httpx.Client(
        base_url=SETTINGS.base_url, timeout=60, follow_redirects=True, cookies=cookie_free_jar()
    ) as client:
        yield client


@pytest.fixture(scope="module")
def live_flows(http) -> dict[str, dict]:
    resp = http.get("/dataflow", headers={"Accept": "application/json"})
    resp.raise_for_status()
    return {ref["id"]: ref for ref in resp.json()["references"].values()}


def test_every_registered_flow_exists(live_flows):
    missing = sorted(set(DATAFLOWS) - set(live_flows))
    assert not missing, f"registered but not served by UNdata: {missing}"


@pytest.mark.parametrize("flow_id", sorted(DATAFLOWS))
def test_registry_dimensions_match_dsd(http, live_flows, flow_id):
    # structure.urn looks like "urn:...DataStructure=WB:WDI(1.0)".
    dsd = live_flows[flow_id]["structure"]["urn"].split("=", 1)[1]
    agency, rest = dsd.split(":", 1)
    dsd_id, version = rest.rstrip(")").split("(")
    resp = http.get(
        f"/datastructure/{agency}/{dsd_id}/{version}",
        headers={"Accept": "application/xml"},
    )
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    dims: list[tuple[int, str]] = []
    for dim_list in root.iter():
        if not dim_list.tag.endswith("}DimensionList"):
            continue
        for dim in dim_list:
            if dim.tag.endswith("}Dimension"):
                dims.append((int(dim.get("position", "0")), dim.get("id", "")))
    assert [name for _, name in sorted(dims)] == DATAFLOWS[flow_id].dimensions


def test_wdi_catalog_codes_exist_on_undata(http, live_flows):
    """The curated WDI catalog uses real UNdata codes with UNdata's own names.

    tests/data/wdi_series_names.json is the offline copy of these names; if
    this fails, UNdata changed its codelist and that file needs refreshing.
    """
    from undata_mcp.reference import WDI_CATALOG

    dsd = live_flows["DF_UNDATA_WDI"]["structure"]["urn"].split("=", 1)[1]
    agency, rest = dsd.split(":", 1)
    dsd_id, version = rest.rstrip(")").split("(")
    resp = http.get(
        f"/datastructure/{agency}/{dsd_id}/{version}",
        params={"references": "children"},
        headers={"Accept": "application/xml"},
    )
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    names: dict[str, str] = {}
    for code in root.iter():
        if code.tag.endswith("}Code") and code.get("id"):
            label = next((n.text or "" for n in code if n.tag.endswith("}Name")), "")
            names[code.get("id", "")] = label
    for _, code, ours in WDI_CATALOG:
        print(f"{code:<21} ours={ours!r} undata={names.get(code)!r}")
    missing = [code for _, code, _ in WDI_CATALOG if code not in names]
    assert not missing, f"catalog codes unknown to UNdata: {missing}"
    renamed = {code: (ours, names[code]) for _, code, ours in WDI_CATALOG if ours != names[code]}
    assert not renamed, f"catalog names differ from UNdata's: {renamed}"


def test_mcp_server_answers_repeated_calls():
    """The cookie bug: through the real server, call after call must answer.

    Uses the Energy dataset (see the module docstring). Before the fix in
    0.2.0, the second call hung until the timeout.
    """
    import os
    import sys

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    # The SDK starts the server with a minimal environment; keep any proxy and
    # custom CA bundle, or the server cannot get out of a proxied network.
    ca_vars = {"SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE"}
    proxy = {
        k: v
        for k, v in os.environ.items()
        if k.lower().endswith("_proxy") or k.upper() in ca_vars
    }
    params = StdioServerParameters(
        command=sys.executable,
        args=["-c", "from undata_mcp.server import main; main()"],
        env={**proxy, "UNDATA_CACHE_BACKEND": "memory", "UNDATA_CACHE_TTL": "0"},
    )

    async def run():
        with anyio.fail_after(240):
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    return [
                        await session.call_tool(
                            "undata_query",
                            {"flow_ref": "energy", "key": key, "start_year": "2019",
                             "end_year": "2020", "limit": 5},
                        )
                        for key in ("A.604..", "A.076..", "A.032..", "A.604..")
                    ]

    for result in anyio.run(run):
        assert not result.isError, result.content


def test_client_answers_consecutive_data_requests():
    """One client, several queries: what the long-lived MCP server does."""

    async def run():
        async with UNdataClient(SETTINGS) as client:
            return [
                await query_service.run_query(client, "energy", key, "2019", "2020")
                for key in ("A.604..", "A.076..", "A.032..")
            ]

    results = anyio.run(run)
    for result in results:
        assert result["total_rows"] > 0, result["key"]
        assert {row["REF_AREA"] for row in result["rows"]} == {result["key"].split(".")[1]}


def test_unknown_dataflow_is_reported_as_not_found():
    from undata_mcp.exceptions import UNdataNotFoundError

    async def run():
        async with UNdataClient(SETTINGS) as client:
            await client.query_data("DF_DOES_NOT_EXIST", "A..PER")

    with pytest.raises(UNdataNotFoundError):
        anyio.run(run)
