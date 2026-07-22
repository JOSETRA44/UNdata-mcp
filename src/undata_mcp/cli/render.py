"""Output rendering and export for the CLI.

A command computes two things: ``data`` (the full nested dict, used for JSON)
and ``rows`` (a flat list of dicts, used for table/CSV/Parquet). This module
turns either into the requested output format.
"""

from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()
err_console = Console(stderr=True, style="bold red")

FORMATS = ("table", "json", "csv", "parquet")


def _to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def _rows_to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    # Union of keys preserves columns even when rows are ragged.
    fieldnames: list[str] = []
    for row in rows:
        for k in row:
            if k not in fieldnames:
                fieldnames.append(k)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _write_parquet(rows: list[dict], path: Path) -> None:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError(
            "Parquet export needs the optional 'export' extra. "
            "Install it with:  uv tool install 'undata-mcp[export]'  "
            "(or  pip install 'undata-mcp[export]')."
        ) from exc

    table = pa.Table.from_pylist(rows)
    pq.write_table(table, path)


def _render_table(rows: list[dict], title: str) -> None:
    if not rows:
        console.print(f"[yellow]{title}: no rows.[/yellow]")
        return
    columns: list[str] = []
    for row in rows:
        for k in row:
            if k not in columns:
                columns.append(k)
    table = Table(title=title, header_style="bold cyan", show_lines=False)
    for col in columns:
        table.add_column(str(col))
    for row in rows:
        table.add_row(*[_fmt_cell(row.get(col)) for col in columns])
    console.print(table)


def _fmt_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:,.4g}"
    return str(value)


def output_result(
    data: Any,
    rows: list[dict],
    fmt: str,
    output: Path | None,
    title: str = "Result",
) -> None:
    """Render ``data``/``rows`` in ``fmt``, to ``output`` file or stdout."""
    if fmt == "json":
        text = _to_json(data)
        _emit_text(text, output)
    elif fmt == "csv":
        text = _rows_to_csv(rows)
        _emit_text(text, output)
    elif fmt == "parquet":
        if output is None:
            raise RuntimeError("Parquet output requires --output/-o FILE.")
        _write_parquet(rows, output)
        console.print(f"[green]Wrote {len(rows)} rows ->[/green] {output}")
    else:  # table
        if output is not None:
            _emit_text(_rows_to_csv(rows), output)
        else:
            _render_table(rows, title)


def _emit_text(text: str, output: Path | None) -> None:
    if output is None:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
    else:
        output.write_text(text, encoding="utf-8")
        console.print(f"[green]Wrote ->[/green] {output}")
