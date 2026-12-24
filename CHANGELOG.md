# Changelog

## [0.2.0]

### Added
- Command-line tool `undata` (Typer) with commands `dataflows`, `datasets`, `wdi`, `profile`,
  `search`, `mdg`, `compare`, `query`, plus the reference commands `prompt`, `guide`,
  `countries`, `catalog` and `mcp-config`. Output as table, JSON, CSV or Parquet
  (`[export]` extra), with a disk cache.
- Shared prompts and reference content (API guide, country codes, WDI indicator catalog) used
  by both the MCP server and the CLI.
- GitHub Actions: lint and type check, offline tests on Linux and Windows, package build and
  metadata check, `server.json` validation against the MCP Registry schema, and a weekly live
  check against the UNdata API.
- `server.json` with the MCP Registry metadata and the `mcp-name` marker in the README.
- Release workflow (`release.yml`) that publishes to PyPI and the MCP Registry from a `v*` tag.

### Fixed
- The client no longer stores the load-balancer cookie that made every MCP call after the first
  one hang until timeout.
- Unknown dataflows are reported as not found instead of as empty results, and server errors are
  typed instead of looking like empty data.
- The MCP handshake reports this package's version as `serverInfo.version`; it used to report the
  MCP SDK's version.
- MDG results no longer label every value of a series with the unit of its first row. When a
  series comes in several units, each value carries its own unit.
- The WDI catalog (resource, `undata catalog` and the keyword search) uses UNdata's official
  series names. Three codes UNdata does not have were replaced by the ones it has:
  `SH_XPD_CHEX_GD_ZS` → `SH_XPD_TOTL_ZS`, `SH_HIV_INCD` → `SH_DYN_AIDS_ZS`,
  `IT_NET_USER_ZS` → `IT_NET_USER_P2`. `SI_POV_DDAY` is the $1.25-a-day line on UNdata, not
  $2.15 as the catalog said.
- The analysis prompts no longer point to a series UNdata does not have (`IT_NET_USER_ZS`).

## Earlier

Initial MCP server for the UNdata SDMX API. Never released on PyPI.
