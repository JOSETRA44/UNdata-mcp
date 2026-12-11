"""HTTP status handling in ``UNdataClient``.

Regression tests for two inverted cases found against the live API:
a real "no data" answer (404 NoRecordsFound) used to raise an error, and a
server failure (500) used to come back as an empty result, which the services
then reported as "verify the ISO-3 code".
"""

import anyio
import httpx
import pytest

from tests.conftest import (
    NO_RECORDS_BODY,
    SERVER_ERROR_BODY,
    SHORT_KEY_BODY,
    UNKNOWN_FLOW_BODY,
    WDI_CSV,
)
from undata_mcp.client import UNdataClient
from undata_mcp.config import UNdataSettings
from undata_mcp.exceptions import (
    UNdataAPIError,
    UNdataConnectionError,
    UNdataError,
    UNdataNotFoundError,
    UNdataServerError,
    UNdataTimeoutError,
)
from undata_mcp.services import wdi as wdi_service


def _query(client, flow="DF_UNDATA_WDI", key="A..PER", start=None, end=None):
    async def run():
        async with client:
            return await client.query_data(flow, key, start, end)

    return anyio.run(run)


def _query_twice(client):
    async def run():
        async with client:
            first = await client.query_data("DF_UNDATA_WDI", "A..PER")
            second = await client.query_data("DF_UNDATA_WDI", "A..PER")
            return first, second

    return anyio.run(run)


class TestSuccess:
    def test_returns_csv_and_sends_period_params(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(200, text=WDI_CSV))
        text = _query(client, start="2020", end="2022")
        assert text == WDI_CSV
        request = transport.requests[0]
        assert request.url.path == "/ws/rest/data/DF_UNDATA_WDI/A..PER/"
        assert request.url.params["startPeriod"] == "2020"
        assert request.url.params["endPeriod"] == "2022"
        assert request.headers["Accept"] == "text/csv"

    def test_success_is_cached(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(200, text=WDI_CSV))
        assert _query_twice(client) == (WDI_CSV, WDI_CSV)
        assert len(transport.requests) == 1


class TestNoData:
    def test_404_no_records_is_empty_not_error(self, make_client):
        client, _ = make_client(lambda r: httpx.Response(404, text=NO_RECORDS_BODY))
        assert _query(client) == ""

    def test_no_records_body_with_whitespace_is_still_empty(self, make_client):
        client, _ = make_client(lambda r: httpx.Response(404, text=NO_RECORDS_BODY + "\r\n"))
        assert _query(client) == ""

    def test_unknown_dataflow_404_is_an_error_not_empty(self, make_client):
        # Same status as "no data", different meaning: the dataflow id is wrong.
        client, transport = make_client(lambda r: httpx.Response(404, text=UNKNOWN_FLOW_BODY))
        with pytest.raises(UNdataNotFoundError) as info:
            _query(client, flow="DF_NOPE")
        assert info.value.status_code == 404
        assert "Could not find Dataflow" in str(info.value)
        assert len(transport.requests) == 1  # not retried

    def test_unknown_dataflow_is_not_cached_as_empty(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(404, text=UNKNOWN_FLOW_BODY))
        for _ in range(2):
            with pytest.raises(UNdataNotFoundError):
                _query(client, flow="DF_NOPE")
        assert len(transport.requests) == 2

    def test_empty_answer_is_cached(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(404, text=NO_RECORDS_BODY))
        assert _query_twice(client) == ("", "")
        assert len(transport.requests) == 1


class TestServerError:
    def test_500_raises_typed_server_error(self, make_client):
        client, _ = make_client(lambda r: httpx.Response(500, text=SERVER_ERROR_BODY))
        with pytest.raises(UNdataServerError) as info:
            _query(client)
        assert info.value.status_code == 500
        assert "not an empty result" in str(info.value)

    def test_500_is_not_retried(self, make_client):
        # Measured: UNdata takes ~16 s to produce this 500 and it is
        # deterministic, so retrying would only triple the wait.
        client, transport = make_client(lambda r: httpx.Response(500, text=SERVER_ERROR_BODY))
        with pytest.raises(UNdataServerError):
            _query(client)
        assert len(transport.requests) == 1

    def test_500_is_not_cached(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(500, text=SERVER_ERROR_BODY))
        for _ in range(2):
            with pytest.raises(UNdataServerError):
                _query(client)
        assert len(transport.requests) == 2

    def test_service_no_longer_blames_the_country_code(self, make_client):
        client, _ = make_client(lambda r: httpx.Response(500, text=SERVER_ERROR_BODY))

        async def run():
            async with client:
                return await wdi_service.get_wdi_data(client, "PER")

        with pytest.raises(UNdataServerError):
            anyio.run(run)

    def test_transient_503_is_retried_then_succeeds(self, make_client):
        answers = iter([httpx.Response(503), httpx.Response(200, text=WDI_CSV)])
        client, transport = make_client(lambda r: next(answers))
        assert _query(client) == WDI_CSV
        assert len(transport.requests) == 2

    def test_persistent_503_raises_after_all_attempts(self, make_client):
        client, transport = make_client(lambda r: httpx.Response(503), UNDATA_MAX_RETRIES=2)
        with pytest.raises(UNdataServerError):
            _query(client)
        assert len(transport.requests) == 3


class TestClientError:
    def test_422_bad_key_is_api_error_not_server_error(self, make_client):
        client, _ = make_client(lambda r: httpx.Response(422, text=SHORT_KEY_BODY))
        with pytest.raises(UNdataAPIError) as info:
            _query(client, flow="DF_UNData_UNFCC")
        assert not isinstance(info.value, UNdataServerError)
        assert info.value.status_code == 422
        assert "expecting 4 got 3" in str(info.value)


class TestNetworkFailures:
    def test_connection_error_is_typed_and_retried(self, make_client):
        def refuse(request):
            raise httpx.ConnectError("All connection attempts failed", request=request)

        client, transport = make_client(refuse, UNDATA_MAX_RETRIES=1)
        with pytest.raises(UNdataConnectionError) as info:
            _query(client)
        assert isinstance(info.value, UNdataError)
        assert len(transport.requests) == 2

    def test_connection_recovers_on_retry(self, make_client):
        calls = {"n": 0}

        def flaky(request):
            calls["n"] += 1
            if calls["n"] == 1:
                raise httpx.ConnectError("reset", request=request)
            return httpx.Response(200, text=WDI_CSV)

        client, _ = make_client(flaky)
        assert _query(client) == WDI_CSV

    def test_timeout_is_typed(self, make_client):
        def slow(request):
            raise httpx.ReadTimeout("timed out", request=request)

        client, transport = make_client(slow, UNDATA_MAX_RETRIES=0)
        with pytest.raises(UNdataTimeoutError):
            _query(client)
        assert len(transport.requests) == 1


class TestDataflows:
    def test_dataflows_json_and_cache(self, make_client):
        payload = {"references": {}}
        client, transport = make_client(lambda r: httpx.Response(200, json=payload))

        async def run():
            async with client:
                return await client.get_dataflows(), await client.get_dataflows()

        assert anyio.run(run) == (payload, payload)
        assert len(transport.requests) == 1
        assert transport.requests[0].headers["Accept"] == "application/json"


class TestCookies:
    """UNdata's load balancer cookie made follow-up requests hang (2026-12-11)."""

    def test_affinity_cookie_is_never_sent_back(self, make_client):
        cookie = "NSC_EFTB_tubutq01_IUUQT_mcwt=ffffffff098a6e21; path=/; httponly"

        def respond(request):
            headers = {"Set-Cookie": cookie}
            if request.url.path.endswith("/dataflow"):
                return httpx.Response(200, json={"references": {}}, headers=headers)
            return httpx.Response(200, text=WDI_CSV, headers=headers)

        client, transport = make_client(respond)

        async def run():
            async with client:
                await client.query_data("DF_UNDATA_WDI", "A..PER")
                await client.query_data("DF_UNDATA_WDI", "A..COL")
                await client.get_dataflows()

        anyio.run(run)
        assert len(transport.requests) == 3
        assert all("cookie" not in r.headers for r in transport.requests)


class TestLifecycle:
    def test_use_outside_context_manager_is_a_clear_error(self):
        client = UNdataClient(UNdataSettings(_env_file=None))
        with pytest.raises(RuntimeError, match="async with"):
            anyio.run(client.query_data, "DF_UNDATA_WDI", "A..PER")
