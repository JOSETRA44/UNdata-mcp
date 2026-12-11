"""End-to-end CLI behaviour with a scripted UNdata transport.

These reproduce, offline, the failures seen with the real CLI on 2026-12-11:
a UNdata outage reported as "verify the ISO-3 code" with exit code 0, raw
httpx tracebacks when the network is down, and an ExceptionGroup traceback
from ``undata compare``.
"""

import json

import httpx
import pytest
from typer.testing import CliRunner

from tests.conftest import NO_RECORDS_BODY, SERVER_ERROR_BODY, UNKNOWN_FLOW_BODY, WDI_CSV
from undata_mcp.cache import MemoryCache
from undata_mcp.cli import main as cli
from undata_mcp.client import UNdataClient

runner = CliRunner()


@pytest.fixture
def respond_with(monkeypatch):
    """Make every CLI command talk to a scripted transport instead of UNdata."""

    def _install(responder):
        transport = httpx.MockTransport(responder)

        def fake_from_settings(settings):
            return UNdataClient(settings, MemoryCache(), transport=transport)

        monkeypatch.setattr(cli.UNdataClient, "from_settings", staticmethod(fake_from_settings))

    return _install


def _refuse(request):
    raise httpx.ConnectError("All connection attempts failed", request=request)


def test_wdi_json_success(respond_with):
    respond_with(lambda r: httpx.Response(200, text=WDI_CSV))
    result = runner.invoke(cli.app, ["wdi", "PER", "--format", "json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["by_country"]["PER"]["NY_GDP_PCAP_CD"]["2022"] == pytest.approx(6814.35)


def test_server_outage_fails_loudly(respond_with):
    respond_with(lambda r: httpx.Response(500, text=SERVER_ERROR_BODY))
    result = runner.invoke(cli.app, ["wdi", "PER", "--format", "json"])
    assert result.exit_code == 1
    assert "UNdata server error (HTTP 500)" in result.stderr
    assert "ISO-3" not in result.stdout + result.stderr


def test_no_records_is_an_empty_result_not_an_error(respond_with):
    respond_with(lambda r: httpx.Response(404, text=NO_RECORDS_BODY))
    result = runner.invoke(
        cli.app, ["query", "countrydata", "......PER.", "--years", "2020:2021", "-f", "json"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["total_rows"] == 0


def test_unknown_dataflow_fails_instead_of_printing_an_empty_table(respond_with):
    respond_with(lambda r: httpx.Response(404, text=UNKNOWN_FLOW_BODY))
    result = runner.invoke(cli.app, ["query", "DF_NOPE", "A..PER", "-f", "json"])
    assert result.exit_code == 1
    assert "Could not find Dataflow" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize(
    "args",
    [["wdi", "PER"], ["compare", "PER", "COL", "BRA"], ["dataflows"]],
)
def test_network_down_gives_clean_error(respond_with, args):
    respond_with(_refuse)
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 1
    assert "Could not reach UNdata" in result.stderr
    # No raw exception escaped to the user.
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_search_education_finds_enrollment(respond_with):
    respond_with(lambda r: httpx.Response(200, text=WDI_CSV))
    result = runner.invoke(cli.app, ["search", "education", "-f", "json"])
    assert result.exit_code == 0, result.output
    codes = {m["series_code"] for m in json.loads(result.stdout)["series"]}
    assert codes == {"SE_PRM_ENRR"}


def test_mcp_config_points_at_installed_command():
    result = runner.invoke(cli.app, ["mcp-config"])
    assert result.exit_code == 0
    assert json.loads(result.stdout) == {
        "mcpServers": {"undata": {"command": "undata-mcp", "args": []}}
    }
