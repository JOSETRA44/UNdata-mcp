# UNdata MCP server and CLI: United Nations open data for AI assistants and the terminal

[![CI](https://github.com/JOSETRA44/UNdata-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/JOSETRA44/UNdata-mcp/actions/workflows/ci.yml)

**undata-mcp** lets you get United Nations statistics from [UNdata](https://data.un.org/) (the UN
Statistics Division's open data portal) in two ways:

- as an **MCP server**, so an AI assistant that supports the Model Context Protocol (Claude, Claude
  Code, Antigravity, etc.) can look up and compare country indicators for you;
- as a **command-line tool** (`undata`) that prints tables or exports JSON, CSV or Parquet for your
  own analysis.

It is meant for students, researchers, economists and journalists who need international indicators
by country: GDP, GDP per capita, inflation, poverty, inequality (Gini), life expectancy, school
enrollment, population and more. It reads the World Bank's **World Development Indicators (WDI)**,
the **Millennium Development Goals (MDG)** database and the other datasets UNdata publishes through
its public [SDMX REST API](https://data.un.org/Host.aspx?Content=API). No API key is needed.

Author: **José Gabriel Huanaco Muñoz** ([@JOSETRA44](https://github.com/JOSETRA44)).

<!-- mcp-name: io.github.JOSETRA44/undata-mcp -->

> **En español:** servidor MCP y herramienta de línea de comandos para consultar datos abiertos de
> las Naciones Unidas (UNdata): indicadores del Banco Mundial (WDI), Objetivos de Desarrollo del
> Milenio y otras estadísticas por país, desde un asistente de IA o desde la terminal.

## What you can do

| Task | MCP tool | CLI command |
|------|----------|-------------|
| List the datasets UNdata offers | `undata_list_dataflows` | `undata dataflows` |
| WDI indicators for one country over time | `undata_get_wdi_data` | `undata wdi PER --years 2015:2023` |
| Latest value of every WDI indicator for a country | `undata_get_country_profile` | `undata profile PER` |
| Find indicator codes by keyword (e.g. "inflation") | `undata_search_wdi_series` | `undata search inflation` |
| Millennium Development Goals data for a country | `undata_get_mdg_data` | `undata mdg PER` |
| Compare several countries on the same indicators | `undata_compare_countries` | `undata compare PER COL BRA` |
| Any other UNdata dataset (raw SDMX query) | `undata_query` | `undata query wdi A..PER` |

Countries use ISO-3 codes (`PER` Peru, `BRA` Brazil, `COL` Colombia, `USA`, ...). `undata countries`
lists common ones and `undata catalog` lists common WDI indicator codes by topic.

The server also exposes three guided prompts (country economic analysis, MDG progress, country
comparison) and three reference documents (API guide, country codes, WDI indicator catalog). The CLI
can print the same content (`undata prompt`, `undata guide`, `undata countries`, `undata catalog`).

## Install

Install it from [PyPI](https://pypi.org/project/undata-mcp/). You need
[uv](https://docs.astral.sh/uv/) and Python 3.11 or newer (uv can install Python for you).

```bash
# Install both commands, `undata` (CLI) and `undata-mcp` (MCP server), on your PATH
uv tool install undata-mcp
uv tool install "undata-mcp[export]"   # with Parquet export

# Or try it once without installing
uvx --from undata-mcp undata wdi PER --years 2020:2023
```

To run the development version instead, install from GitHub:
`uv tool install git+https://github.com/JOSETRA44/UNdata-mcp`.

From a local clone you can also run `./install.sh` (macOS/Linux, `--export` for Parquet) or
`./install.ps1` (Windows, `-Export`), which call `uv tool install` for you. If your shell cannot find
`undata` afterwards, run `uv tool update-shell` and open a new terminal.

## Use it from an AI assistant (MCP)

After installing, the MCP server is the `undata-mcp` command (stdio transport). `undata mcp-config`
prints a ready-to-paste config block:

```json
{
  "mcpServers": {
    "undata": { "command": "undata-mcp", "args": [] }
  }
}
```

Claude Code: `claude mcp add undata -- undata-mcp`.

To run the server straight from a clone instead (useful while developing), point the client at
`uv`: `"command": "uv", "args": ["--directory", "/path/to/UNdata-mcp", "run", "undata-mcp"]`
(`undata mcp-config --directory /path/to/UNdata-mcp` prints this form). `undata serve` is the same
as `undata-mcp`.

## Use it from the terminal

```bash
undata dataflows                                   # datasets available on UNdata (live)
undata datasets                                    # datasets this tool knows, with aliases (offline)

undata wdi PER --years 2015:2023                   # all WDI indicators for Peru
undata wdi PER --series NY_GDP_PCAP_CD             # only GDP per capita
undata profile PER                                 # latest value per indicator, last 5 years
undata profile PER --year 2022                     # ... for one year
undata search education --country BRA              # indicator codes about education
undata mdg PER --years 2000:2015                   # Millennium Development Goals

undata compare PER COL BRA --series NY_GDP_PCAP_CD # same indicator, several countries
undata compare PER COL --format csv -o out.csv     # export for Excel, R, pandas...
undata compare PER COL --format parquet -o out.parquet   # needs the [export] extra

undata query wdi A..PER --years 2020:2023          # raw SDMX key (dataset id or alias)
```

Every data command accepts `--format table|json|csv|parquet` (default `table`) and
`--output/-o FILE`. The reference commands accept `--raw` for plain text.

`undata search` matches your keyword against the indicator code and, for the indicators in
`undata catalog`, against their English name and topic. Other indicators are found by code only.

## Configuration

Everything is optional. Set environment variables or put them in a `.env` file (see `.env.example`):

| Variable | Default | Meaning |
|----------|---------|---------|
| `UNDATA_BASE_URL` | `https://data.un.org/ws/rest` | SDMX REST endpoint |
| `UNDATA_TIMEOUT` | `60` | HTTP timeout in seconds |
| `UNDATA_MAX_RETRIES` | `2` | Retries for timeouts, network errors and HTTP 502/503/504 |
| `UNDATA_CACHE_TTL` | `600` | Cache lifetime in seconds (`0` disables it) |
| `UNDATA_CACHE_BACKEND` | `memory` | `memory` or `disk`; the CLI always uses `disk` |
| `UNDATA_CACHE_DIR` | OS cache dir | Where the disk cache lives |

## Errors and known limitations

- **No data vs. failure.** When UNdata has no observations for a query it answers
  `404 NoRecordsFound`; the tool returns an empty result with a note. When UNdata itself fails
  (HTTP 5xx) you get an explicit "UNdata server error", never an empty table that looks like a
  wrong country code. Network problems and timeouts are reported the same way.
- **Unknown dataset.** A dataset id that UNdata does not know is reported as "Not found on UNdata",
  not as an empty result.
- **UNdata outages.** UNdata sometimes fails on its side for a whole dataset. On 11 and again on
  24 December 2026, every WDI and MDG data request we tried (Peru, Brazil, United States, any
  period, with or without a series in the key) got HTTP 500 after about 16 seconds, while the
  dataset list and the Energy dataset kept working. The WDI and MDG tools therefore return a
  "UNdata server error" until UNdata fixes this; there is nothing to fix on your side.
- **Older WDI vintage.** UNdata's copy of the World Development Indicators is older than the
  World Bank's current release. Its codes and names differ: `SI_POV_DDAY` is the poverty headcount
  at **$1.25 a day (PPP)**, and newer World Bank codes such as `IT_NET_USER_ZS`,
  `SH_XPD_CHEX_GD_ZS` or `SH_HIV_INCD` do not exist there. The names in `undata catalog` are
  UNdata's own names for its codes (checked against its codelist on 24 December 2026, and every
  week by the live tests).
- **Unit multipliers.** Values are returned as UNdata publishes them. Rows from `undata query`
  keep the `UNIT_MULT` column: multiply `OBS_VALUE` by 10^`UNIT_MULT` (the Energy dataset uses
  `3`, thousands, for some rows). The WDI tools return values only; whether UNdata's WDI uses a
  non-zero multiplier could not be checked while WDI answers HTTP 500.
- **MDG units.** A series can come back in more than one unit. Then the series has no single
  `unit`, `units` lists them, and each value carries its own `unit`.
- SDMX keys are positional (dimensions separated by dots). `undata datasets` and the API guide
  (`undata guide`) show the dimensions of each known dataset.

## How it is built

The CLI and the MCP tools are thin adapters over one shared service layer, so both always return the
same data.

```
services/      async logic shared by CLI and MCP (get_wdi_data, compare_countries, ...)
tools/  cli/   adapters: MCP tools (FastMCP) and Typer commands
registry.py    dataset definitions (dimension order checked against UNdata's DSDs)
client.py      async httpx client: retries, typed errors, pluggable cache
cache.py       MemoryCache (server) and DiskCache (CLI)
reference.py   API guide, country codes and WDI catalog shared by both interfaces
```

Adding a dataset means adding one `DataflowSpec` entry to `registry.py`.

## Development

```bash
uv sync                      # install the locked dependencies (uv.lock)
uv run pytest                # offline test suite
uv run pytest -m live        # optional: check the registry against the live UNdata API
uv run ruff check src tests  # lint
uv run mypy                  # type check
```

On every push and pull request, GitHub Actions (`.github/workflows/ci.yml`) runs Ruff and mypy, the
offline test suite on Linux (Python 3.11, 3.12 and 3.13) and Windows, and builds the package: it
checks the PyPI metadata, validates `server.json` against the MCP Registry schema and runs the test
suite again against the built wheel. The tests marked `live` run once a week against the real UNdata
API (`.github/workflows/live-api.yml`), so a UNdata outage does not block pull requests.

## License

MIT, as declared in `pyproject.toml`.

UNdata content is published by the United Nations; check the
[UNdata terms of use](https://data.un.org/Host.aspx?Content=UNdataUse) before redistributing data.
