"""The MCP server as a client sees it: a real ``undata-mcp`` process on stdio.

Starts the server in a subprocess and talks to it with the official MCP client,
so this covers startup, tool/prompt/resource registration and how errors reach
the assistant. It stays offline: listing needs no network, and the error case
points the server at a closed local port.
"""

from __future__ import annotations

import sys

import anyio
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXPECTED_TOOLS = {
    "undata_list_dataflows",
    "undata_get_wdi_data",
    "undata_get_country_profile",
    "undata_search_wdi_series",
    "undata_get_mdg_data",
    "undata_query",
    "undata_compare_countries",
}
EXPECTED_PROMPTS = {
    "country_economic_analysis",
    "development_goals_progress",
    "compare_countries",
}
EXPECTED_RESOURCES = {
    "undata://api-guide",
    "undata://country-codes",
    "undata://wdi-series-catalog",
}


def _server(tmp_path, **env: str) -> StdioServerParameters:
    # Run the same entry point as the ``undata-mcp`` console script, with the
    # interpreter running the tests (the dev venv, or a venv with the built
    # wheel in CI). ``cwd`` is empty so no stray ``.env`` is loaded. The MCP SDK
    # passes only a minimal environment (no proxy variables) plus ``env``.
    return StdioServerParameters(
        command=sys.executable,
        args=["-c", "from undata_mcp.server import main; main()"],
        env={"UNDATA_CACHE_BACKEND": "memory", **env},
        cwd=str(tmp_path),
    )


def _run(params: StdioServerParameters, body):
    async def main():
        with anyio.fail_after(60):
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    return await body(session)

    return anyio.run(main)


def test_server_starts_and_lists_everything(tmp_path):
    async def body(session: ClientSession):
        tools = await session.list_tools()
        prompts = await session.list_prompts()
        resources = await session.list_resources()
        return tools, prompts, resources

    tools, prompts, resources = _run(_server(tmp_path), body)

    assert {t.name for t in tools.tools} == EXPECTED_TOOLS
    assert all(t.description for t in tools.tools)
    assert {p.name for p in prompts.prompts} == EXPECTED_PROMPTS
    assert {str(r.uri) for r in resources.resources} == EXPECTED_RESOURCES


def test_handshake_reports_this_package_version(tmp_path):
    # Regression: FastMCP has no version argument, so serverInfo.version used
    # to be the MCP SDK's version (e.g. "1.28.1") instead of undata-mcp's.
    import tomllib
    from pathlib import Path

    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    expected = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]

    async def main():
        with anyio.fail_after(60):
            async with stdio_client(_server(tmp_path)) as (read, write):
                async with ClientSession(read, write) as session:
                    return await session.initialize()

    init = anyio.run(main)
    assert init.serverInfo.name == "UNdata Statistics"
    assert init.serverInfo.version == expected


def test_resource_content_is_served(tmp_path):
    async def body(session: ClientSession):
        return await session.read_resource("undata://wdi-series-catalog")  # type: ignore[arg-type]

    result = _run(_server(tmp_path), body)
    text = result.contents[0].text  # type: ignore[union-attr]
    assert "NY_GDP_PCAP_CD" in text
    assert "GDP per capita (current US$)" in text


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("undata_get_wdi_data", {"country": "PER"}),
        ("undata_compare_countries", {"countries": ["PER", "COL"]}),
        ("undata_query", {"flow_ref": "wdi", "key": "A..PER"}),
    ],
)
def test_network_failure_reaches_the_assistant_as_a_tool_error(tmp_path, tool, arguments):
    # Port 9 (discard) on localhost: connection refused, no internet needed.
    params = _server(tmp_path, UNDATA_BASE_URL="http://127.0.0.1:9", UNDATA_MAX_RETRIES="0")

    async def body(session: ClientSession):
        return await session.call_tool(tool, arguments)

    result = _run(params, body)
    assert result.isError
    text = " ".join(c.text for c in result.content if c.type == "text")
    assert "Could not reach UNdata" in text
