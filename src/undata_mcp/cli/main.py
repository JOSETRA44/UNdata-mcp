"""Typer CLI for UNdata.

Every command follows the same shape: parse args → call a service function via
``run_service`` → flatten to rows → hand off to ``render.output_result``.
"""

from __future__ import annotations

import io
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Optional

import anyio
import typer
from dotenv import load_dotenv
from typing_extensions import Annotated

from ..client import UNdataClient
from ..config import get_settings
from ..exceptions import UNdataError
from ..prompt_templates import PROMPTS
from ..reference import REFERENCES
from ..registry import DATAFLOWS
from ..services import compare as compare_service
from ..services import dataflows as dataflows_service
from ..services import mdg as mdg_service
from ..services import query as query_service
from ..services import wdi as wdi_service
from . import render
from .render import err_console, output_result

try:
    __version__ = version("undata-mcp")
except PackageNotFoundError:  # pragma: no cover - source checkout without install
    __version__ = "0.0.0+dev"

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    pretty_exceptions_enable=False,  # we render our own clean error messages
    help="UNdata CLI — UN Statistics open data (SDMX) from your terminal.",
)


def _version_callback(value: bool) -> None:
    if value:
        render.console.print(f"undata {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version_: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version_callback, is_eager=True, help="Show version and exit."
        ),
    ] = False,
) -> None:
    """UNdata — UN Statistics open data (SDMX) as a CLI and MCP server."""

# Reusable option types -----------------------------------------------------

FormatOpt = Annotated[
    str,
    typer.Option(
        "--format",
        "-f",
        help="Output format: table | json | csv | parquet.",
    ),
]
OutputOpt = Annotated[
    Optional[Path],
    typer.Option("--output", "-o", help="Write to FILE instead of stdout."),
]
YearsOpt = Annotated[
    Optional[str],
    typer.Option("--years", help="Year range 'START:END' or single 'YEAR'."),
]


# Plumbing ------------------------------------------------------------------

def _make_settings():
    """CLI processes are short-lived, so force the disk cache backend."""
    settings = get_settings()
    if settings.cache_backend != "disk":
        settings = settings.model_copy(update={"cache_backend": "disk"})
    return settings


def run_service(fn, *args, **kwargs):
    """Run an async service function against a fresh client, synchronously."""

    async def _inner():
        settings = _make_settings()
        async with UNdataClient.from_settings(settings) as client:
            return await fn(client, *args, **kwargs)

    try:
        return anyio.run(_inner)
    except UNdataError as exc:
        err_console.print(f"UNdata error: {exc}", markup=False)
        raise typer.Exit(code=1) from exc


def parse_years(years: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    if not years:
        return None, None
    if ":" in years:
        start, end = years.split(":", 1)
        return (start or None), (end or None)
    return years, years


def _check_format(fmt: str) -> None:
    if fmt not in render.FORMATS:
        err_console.print(
            f"Unknown format '{fmt}'. Choose one of: {', '.join(render.FORMATS)}."
        )
        raise typer.Exit(code=2)


# Row flatteners: nested service output → flat rows for table/csv/parquet ----

def _rows_wide_series_country_year(nested: dict) -> list[dict]:
    """{series: {country: {year: value}}} → [{series, country, year, value}]."""
    rows = []
    for series, by_country in nested.items():
        for country, by_year in by_country.items():
            for year, value in sorted(by_year.items()):
                rows.append(
                    {"series": series, "country": country, "year": year, "value": value}
                )
    return rows


def _rows_country_series_year(nested: dict) -> list[dict]:
    """{country: {series: {year: value}}} → [{country, series, year, value}]."""
    rows = []
    for country, by_series in nested.items():
        for series, by_year in by_series.items():
            for year, value in sorted(by_year.items()):
                rows.append(
                    {"country": country, "series": series, "year": year, "value": value}
                )
    return rows


# Commands ------------------------------------------------------------------

@app.command()
def dataflows(fmt: FormatOpt = "table", output: OutputOpt = None) -> None:
    """List available UNdata datasets."""
    _check_format(fmt)
    data = run_service(dataflows_service.list_dataflows)
    output_result(data, data["dataflows"], fmt, output, title="UNdata dataflows")


@app.command()
def wdi(
    country: Annotated[str, typer.Argument(help="ISO-3 code, e.g. PER")],
    series: Annotated[
        Optional[list[str]],
        typer.Option("--series", "-s", help="Restrict to these WDI series codes."),
    ] = None,
    years: YearsOpt = None,
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """World Development Indicators for one country."""
    _check_format(fmt)
    start, end = parse_years(years)
    data = run_service(wdi_service.get_wdi_data, country, start, end, series)
    rows = _rows_country_series_year(data.get("by_country", {}))
    output_result(data, rows, fmt, output, title=f"WDI — {country.upper()}")


@app.command()
def profile(
    country: Annotated[str, typer.Argument(help="ISO-3 code, e.g. PER")],
    year: Annotated[Optional[str], typer.Option("--year", help="Specific year.")] = None,
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """Latest snapshot across all WDI indicators for a country."""
    _check_format(fmt)
    data = run_service(wdi_service.get_country_profile, country, year)
    rows = []
    for series, by_country in data.get("indicators", {}).items():
        for ctry, obs in by_country.items():
            rows.append(
                {
                    "series": series,
                    "country": ctry,
                    "year": obs.get("year"),
                    "value": obs.get("value"),
                }
            )
    output_result(data, rows, fmt, output, title=f"Profile — {country.upper()}")


@app.command()
def search(
    keyword: Annotated[str, typer.Argument(help="e.g. gdp, poverty, education")],
    country: Annotated[str, typer.Option("--country", "-c")] = "PER",
    year: Annotated[str, typer.Option("--year")] = "2022",
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """Search WDI series codes by keyword."""
    _check_format(fmt)
    data = run_service(wdi_service.search_wdi_series, keyword, country, year)
    output_result(data, data.get("series", []), fmt, output, title=f"Search — {keyword}")


@app.command()
def mdg(
    country: Annotated[str, typer.Argument(help="ISO-3 code, e.g. PER")],
    years: YearsOpt = None,
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """Millennium Development Goals data for one country."""
    _check_format(fmt)
    start, end = parse_years(years)
    data = run_service(mdg_service.get_mdg_data, country, start, end)
    rows = []
    for series, info in data.get("by_series", {}).items():
        for entry in info.get("data", []):
            rows.append({"series": series, "unit": info.get("unit", ""), **entry})
    output_result(data, rows, fmt, output, title=f"MDG — {country.upper()}")


@app.command()
def compare(
    countries: Annotated[list[str], typer.Argument(help="ISO-3 codes, e.g. PER COL BRA")],
    series: Annotated[
        Optional[list[str]],
        typer.Option("--series", "-s", help="WDI series codes to compare."),
    ] = None,
    years: YearsOpt = None,
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """Compare WDI indicators across several countries."""
    _check_format(fmt)
    start, end = parse_years(years)
    data = run_service(
        compare_service.compare_countries, countries, series, start, end
    )
    rows = _rows_wide_series_country_year(data.get("comparison", {}))
    output_result(
        data, rows, fmt, output, title=f"Compare — {', '.join(c.upper() for c in countries)}"
    )


@app.command()
def query(
    flow_ref: Annotated[str, typer.Argument(help="Dataflow id or alias, e.g. wdi")],
    key: Annotated[str, typer.Argument(help="SDMX dimension key, e.g. A..PER")],
    years: YearsOpt = None,
    limit: Annotated[int, typer.Option("--limit", help="Max rows.")] = 200,
    fmt: FormatOpt = "table",
    output: OutputOpt = None,
) -> None:
    """Generic SDMX query against any dataflow."""
    _check_format(fmt)
    start, end = parse_years(years)
    data = run_service(query_service.run_query, flow_ref, key, start, end, limit)
    output_result(data, data.get("rows", []), fmt, output, title=f"Query — {flow_ref}")


@app.command(name="datasets")
def datasets() -> None:
    """Show the locally-registered dataflows and their aliases (offline)."""
    from rich.table import Table

    table = Table(title="Registered dataflows", header_style="bold cyan")
    table.add_column("id")
    table.add_column("aliases")
    table.add_column("key dimensions (in order)")
    table.add_column("description")
    for spec in DATAFLOWS.values():
        table.add_row(
            spec.id, ", ".join(spec.aliases), ".".join(spec.dimensions), spec.description
        )
    render.console.print(table)


def _print_reference(name: str, raw: bool) -> None:
    ref = REFERENCES[name]
    text = ref["text"]
    # Render Markdown for humans at a terminal; emit raw text when piped or for
    # AI consumption so the content stays clean and parseable.
    if raw or not render.console.is_terminal or ref["mime"] != "text/markdown":
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
    else:
        from rich.markdown import Markdown

        render.console.print(Markdown(text))


RawOpt = Annotated[bool, typer.Option("--raw", help="Emit plain text (no Markdown rendering).")]


@app.command()
def guide(raw: RawOpt = False) -> None:
    """Show the UNdata API guide (endpoints, key formats, limitations)."""
    _print_reference("guide", raw)


@app.command()
def countries(raw: RawOpt = False) -> None:
    """Show ISO-3 country codes used by WDI and MDG."""
    _print_reference("countries", raw)


@app.command()
def catalog(raw: RawOpt = False) -> None:
    """Show the common WDI series-code catalog grouped by topic."""
    _print_reference("catalog", raw)


@app.command()
def prompt(
    name: Annotated[
        Optional[str], typer.Argument(help="Prompt name (omit to list them).")
    ] = None,
    country: Annotated[
        Optional[str], typer.Option("--country", "-c", help="ISO-3 code(s); comma-separated for compare.")
    ] = None,
    year: Annotated[str, typer.Option("--year", help="Reference year.")] = "2022",
    focus: Annotated[
        str, typer.Option("--focus", help="Focus areas (compare_countries).")
    ] = "gdp poverty health education",
) -> None:
    """Print a guided analysis prompt (same templates the MCP exposes).

    Useful for humans and for external AI agents that want the exact workflow.
    """
    if name is None:
        from rich.table import Table

        table = Table(title="Available prompts", header_style="bold cyan")
        table.add_column("name")
        table.add_column("description")
        table.add_column("params")
        for key, meta in PROMPTS.items():
            params = ", ".join(f"{k}" for k in meta["params"])
            table.add_row(key, meta["description"], params)
        render.console.print(table)
        return

    selected = PROMPTS.get(name)
    if selected is None:
        err_console.print(
            f"Unknown prompt '{name}'. Available: {', '.join(PROMPTS)}.", markup=False
        )
        raise typer.Exit(code=2)

    if country is None:
        err_console.print(f"Prompt '{name}' needs --country.", markup=False)
        raise typer.Exit(code=2)

    fn = selected["fn"]
    if name == "country_economic_analysis":
        text = fn(country, year)
    elif name == "compare_countries":
        text = fn(country, focus)
    else:
        text = fn(country)
    sys.stdout.write(text + "\n")


@app.command(name="mcp-config")
def mcp_config(
    directory: Annotated[
        Optional[str],
        typer.Option("--directory", help="Project path for the uv --directory form."),
    ] = None,
) -> None:
    """Print an MCP client config snippet for this server (for humans and IDEs)."""
    import json

    if directory:
        server = {
            "command": "uv",
            "args": ["--directory", directory, "run", "undata-mcp"],
        }
    else:
        # Installed on PATH via `uv tool install .` — no project directory needed.
        server = {"command": "undata-mcp", "args": []}

    config = {"mcpServers": {"undata": server}}
    sys.stdout.write(json.dumps(config, indent=2) + "\n")


@app.command()
def serve() -> None:
    """Start the MCP server on stdio (same as the `undata-mcp` command)."""
    from ..server import main as server_main

    server_main()


def main() -> None:
    # Windows consoles default to cp1252, which can't encode the box-drawing and
    # arrow characters Rich emits. Force UTF-8 so output never crashes on them.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            try:
                stream.reconfigure(encoding="utf-8")
            except ValueError:
                pass
    load_dotenv()
    try:
        app()
    except (UNdataError, RuntimeError) as exc:
        err_console.print(f"Error: {exc}", markup=False)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
