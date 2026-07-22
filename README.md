# UNdata MCP

MCP server for the [UNdata SDMX REST API](https://data.un.org/Host.aspx?Content=API) — UN Statistics Division open data.

## Features

- **6 tools**: list dataflows, WDI data, MDG data, country profile, series search, generic query
- **3 prompts**: economic analysis, development goals progress, country comparison
- **3 resources**: API guide, country codes, WDI series catalog
- No API key required — UNdata is public

## Installation

```bash
cd C:\Users\USER\source\MCPs\UNdata-mcp
uv sync
uv run undata-mcp   # starts the MCP server on stdio
```

## Configuration

Copy `.env.example` to `.env` to customize settings (all optional):

```
UNDATA_CACHE_TTL=600   # 10-minute cache
UNDATA_TIMEOUT=60      # 60s timeout (SDMX can be slow)
```

## Tools

| Tool | Description |
|------|-------------|
| `undata_list_dataflows` | List all 15 available datasets |
| `undata_get_wdi_data` | World Development Indicators for a country |
| `undata_get_country_profile` | Latest snapshot across all WDI indicators |
| `undata_search_wdi_series` | Find series codes by keyword |
| `undata_get_mdg_data` | Millennium Development Goals data |
| `undata_query` | Generic SDMX query for any dataflow |

## Examples

```
# Get Peru's economic indicators for 2020-2022
undata_get_wdi_data(country="PER", start_year="2020", end_year="2022")

# Compare poverty and GDP for Peru vs Colombia
undata_get_wdi_data(country="PER", series_filter=["SI_POV_DDAY", "NY_GDP_PCAP_CD"])

# Find all education-related series available for Brazil
undata_search_wdi_series(keyword="education", country="BRA")

# Get MDG progress for Peru (2000-2020)
undata_get_mdg_data(country="PER")
```

## Running Tests

```bash
uv run pytest tests/ -v
```
