"""Reference content shared by MCP resources and CLI commands.

These text blocks are the single source of truth. ``resources/guides.py``
serves them as MCP resources; ``cli/`` prints them as commands. Same content,
two interfaces — no duplication.
"""

from __future__ import annotations

API_GUIDE = """# UNdata SDMX API — Quick Reference

## Base URL
`https://data.un.org/ws/rest/`

## Available Dataflows (15 total)
| ID | Agency | Description |
|----|--------|-------------|
| DF_UNDATA_WDI | WB | World Development Indicators (World Bank) |
| DF_UNDATA_MDG | IAEG | Millennium Development Goals indicators |
| DF_SDG_GLH | IAEG-SDGs | SDG Harmonized Global (complex key, may return 500) |
| DF_UNDATA_COUNTRYDATA | UNSD | Comprehensive UN country statistics |
| DF_UNDATA_ENERGY | UNSD | Energy production & consumption |
| DF_UNData_EnergyBalance | UNSD | Energy supply and use balance |
| DF_UNData_UNFCC | UNSD | Greenhouse gas emissions |
| DF_UNData_UIS | UIS | UNESCO education statistics |

## SDMX Key Format
Dimensions separated by dots. Leave blank for "all values":
- WDI: `FREQ.SERIES.REF_AREA` → e.g., `A..PER` (annual, all series, Peru)
- MDG: `FREQ.SERIES.UNIT.LOCATION.AGE_GROUP.SEX.REF_AREA.SOURCE_TYPE` → e.g., `......PER..`

## Response Format
Always use `Accept: text/csv` header — most reliable.

## Time Filtering
Use query params: `?startPeriod=2018&endPeriod=2023`

## Known Limitations
- Specific series in key (e.g., `A.NY_GDP_PCAP_CD.PER`) causes HTTP 500 for some flows
- Solution: leave SERIES blank and filter client-side
- SDG (DF_SDG_GLH) has 15 dimensions — complex to query
- Annual data (FREQ=A) is more complete than monthly/quarterly
"""

COUNTRY_CODES = """# ISO-3 Country Codes for UNdata WDI and MDG

## Latin America
PER = Peru
BRA = Brazil
COL = Colombia
ARG = Argentina
MEX = Mexico
CHL = Chile
ECU = Ecuador
BOL = Bolivia
VEN = Venezuela, RB
PRY = Paraguay
URY = Uruguay
PAN = Panama
CRI = Costa Rica
GTM = Guatemala
HND = Honduras
SLV = El Salvador
NIC = Nicaragua

## North America
USA = United States
CAN = Canada

## Europe
DEU = Germany
GBR = United Kingdom
FRA = France
ESP = Spain
ITA = Italy
PRT = Portugal
NLD = Netherlands
SWE = Sweden
NOR = Norway
POL = Poland
RUS = Russian Federation

## Asia
CHN = China
IND = India
JPN = Japan
KOR = Korea, Republic of
IDN = Indonesia
THA = Thailand
PHL = Philippines
VNM = Vietnam
BGD = Bangladesh
PAK = Pakistan

## Africa
NGA = Nigeria
ZAF = South Africa
KEN = Kenya
ETH = Ethiopia
EGY = Egypt
GHA = Ghana
TZA = Tanzania

## Oceania
AUS = Australia
NZL = New Zealand

Note: WDI uses ISO-3 alpha codes (3 letters).
Some other dataflows (Energy, etc.) may use ISO-3 numeric codes (e.g., 604 for Peru).
"""

# Curated WDI series: (topic, code, name). Single source for the
# ``undata://wdi-series-catalog`` resource, ``undata catalog`` and the series
# search, which matches keywords against these human-readable names.
WDI_CATALOG: tuple[tuple[str, str, str], ...] = (
    ('Economic', 'NY_GDP_MKTP_CD', 'GDP (current US$)'),
    ('Economic', 'NY_GDP_MKTP_PP_CD', 'GDP, PPP (current international $)'),
    ('Economic', 'NY_GDP_PCAP_CD', 'GDP per capita (current US$)'),
    ('Economic', 'NY_GDP_PCAP_PP_CD', 'GDP per capita, PPP (international $)'),
    ('Economic', 'NY_GDP_MKTP_KD_ZG', 'GDP growth (annual %)'),
    ('Economic', 'NE_EXP_GNFS_ZS', 'Exports of goods/services (% of GDP)'),
    ('Economic', 'NE_IMP_GNFS_ZS', 'Imports of goods/services (% of GDP)'),
    ('Economic', 'FP_CPI_TOTL_ZG', 'Inflation, consumer prices (annual %)'),
    ('Economic', 'SL_UEM_TOTL_ZS', 'Unemployment, total (% of labor force)'),
    ('Economic', 'GC_TAX_TOTL_GD_ZS', 'Tax revenue (% of GDP)'),
    ('Poverty & Inequality', 'SI_POV_DDAY', 'Poverty headcount $2.15/day (% population)'),
    ('Poverty & Inequality', 'SI_POV_NAHC', 'Poverty headcount, national lines (%)'),
    ('Poverty & Inequality', 'SI_POV_GINI', 'Gini index (income inequality)'),
    ('Poverty & Inequality', 'NY_GNP_PCAP_CD', 'GNI per capita, Atlas method (US$)'),
    ('Demographics', 'SP_POP_TOTL', 'Population, total'),
    ('Demographics', 'SP_POP_GROW', 'Population growth (annual %)'),
    ('Demographics', 'SP_DYN_LE00_IN', 'Life expectancy at birth, total (years)'),
    ('Demographics', 'SP_DYN_TFRT_IN', 'Fertility rate (births per woman)'),
    ('Demographics', 'SP_DYN_IMRT_IN', 'Infant mortality rate (per 1,000 live births)'),
    ('Demographics', 'SP_URB_TOTL_IN_ZS', 'Urban population (% of total)'),
    ('Education', 'SE_ADT_LITR_ZS', 'Literacy rate, adult total (%)'),
    ('Education', 'SE_PRM_ENRR', 'School enrollment, primary (% gross)'),
    ('Education', 'SE_SEC_ENRR', 'School enrollment, secondary (% gross)'),
    ('Education', 'SE_TER_ENRR', 'School enrollment, tertiary (% gross)'),
    ('Education', 'SE_XPD_TOTL_GD_ZS', 'Government expenditure on education (% of GDP)'),
    ('Health', 'SH_XPD_CHEX_GD_ZS', 'Current health expenditure (% of GDP)'),
    ('Health', 'SH_DYN_MORT', 'Under-5 mortality rate (per 1,000 live births)'),
    ('Health', 'SH_STA_MALN_ZS', 'Malnutrition prevalence (% under 5)'),
    ('Health', 'SH_HIV_INCD', 'Incidence of HIV (per 1,000 uninfected population)'),
    ('Environment', 'EN_ATM_CO2E_KT', 'CO2 emissions (kt)'),
    ('Environment', 'EN_ATM_CO2E_PC', 'CO2 emissions (metric tons per capita)'),
    ('Environment', 'EG_ELC_ACCS_ZS', 'Access to electricity (% of population)'),
    ('Environment', 'EG_USE_PCAP_KG_OE', 'Energy use (kg of oil equivalent per capita)'),
    ('Finance & Trade', 'DT_DOD_DECT_CD', 'External debt stocks, total (current US$)'),
    ('Finance & Trade', 'BX_KLT_DINV_CD_WD', 'FDI net inflows (BoP, current US$)'),
    ('Finance & Trade', 'MS_MIL_XPND_GD_ZS', 'Military expenditure (% of GDP)'),
    ('Finance & Trade', 'TX_VAL_TECH_MF_ZS', 'High-technology exports (% of manufactured exports)'),
    ('Technology', 'IT_NET_USER_ZS', 'Individuals using the Internet (% of population)'),
    ('Technology', 'IT_CEL_SETS_P2', 'Mobile cellular subscriptions (per 100 people)'),
)


def _render_catalog(catalog: tuple[tuple[str, str, str], ...]) -> str:
    lines = ["# Common WDI Series Codes"]
    current = None
    for topic, code, name in catalog:
        if topic != current:
            lines += ["", f"## {topic}"]
            current = topic
        lines.append(f"{code:<21} — {name}")
    return "\n".join(lines) + "\n"


WDI_SERIES = _render_catalog(WDI_CATALOG)

# Code -> name lookup for search results.
WDI_SERIES_NAMES: dict[str, str] = {code: name for _, code, name in WDI_CATALOG}
WDI_SERIES_TOPICS: dict[str, str] = {code: topic for topic, code, _ in WDI_CATALOG}

# Registry so both interfaces can enumerate references uniformly.
REFERENCES: dict[str, dict[str, str]] = {
    "guide": {
        "uri": "undata://api-guide",
        "title": "UNdata API Guide",
        "mime": "text/markdown",
        "text": API_GUIDE,
    },
    "countries": {
        "uri": "undata://country-codes",
        "title": "Country Codes",
        "mime": "text/plain",
        "text": COUNTRY_CODES,
    },
    "catalog": {
        "uri": "undata://wdi-series-catalog",
        "title": "WDI Series Catalog",
        "mime": "text/plain",
        "text": WDI_SERIES,
    },
}
