"""UNdata MCP — SDMX API for UN Statistics Division open data."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("undata-mcp")
except PackageNotFoundError:  # pragma: no cover - source checkout without install
    __version__ = "0.0.0+dev"
