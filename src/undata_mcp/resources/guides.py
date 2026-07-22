from mcp.server.fastmcp import FastMCP

_API_GUIDE = """# UNdata SDMX API — Quick Reference

## Base URL
`https://data.un.org/ws/rest/`

## Available Dataflows (15 total)
| ID | Agency | Description |
|----|--------|-------------|
| DF_UNDATA_WDI | WB | World Development Indicators — 154 series, 260 countries |
| DF_UNDATA_MDG | IAEG | Millennium Development Goals — 94 series, 2000-2020 |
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

_COUNTRY_CODES = """# ISO-3 Country Codes for UNdata WDI and MDG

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

_WDI_SERIES = """# Common WDI Series Codes

## Economic
NY_GDP_MKTP_CD        — GDP (current US$)
NY_GDP_MKTP_PP_CD     — GDP, PPP (current international $)
NY_GDP_PCAP_CD        — GDP per capita (current US$)
NY_GDP_PCAP_PP_CD     — GDP per capita, PPP (international $)
NY_GDP_MKTP_KD_ZG     — GDP growth (annual %)
NE_EXP_GNFS_ZS        — Exports of goods/services (% of GDP)
NE_IMP_GNFS_ZS        — Imports of goods/services (% of GDP)
FP_CPI_TOTL_ZG        — Inflation, consumer prices (annual %)
SL_UEM_TOTL_ZS        — Unemployment, total (% of labor force)
GC_TAX_TOTL_GD_ZS     — Tax revenue (% of GDP)

## Poverty & Inequality
SI_POV_DDAY           — Poverty headcount $2.15/day (% population)
SI_POV_NAHC           — Poverty headcount, national lines (%)
SI_POV_GINI           — Gini index (income inequality)
NY_GNP_PCAP_CD        — GNI per capita, Atlas method (US$)

## Demographics
SP_POP_TOTL           — Population, total
SP_POP_GROW           — Population growth (annual %)
SP_DYN_LE00_IN        — Life expectancy at birth, total (years)
SP_DYN_TFRT_IN        — Fertility rate (births per woman)
SP_DYN_IMRT_IN        — Infant mortality rate (per 1,000 live births)
SP_URB_TOTL_IN_ZS     — Urban population (% of total)

## Education
SE_ADT_LITR_ZS        — Literacy rate, adult total (%)
SE_PRM_ENRR           — School enrollment, primary (% gross)
SE_SEC_ENRR           — School enrollment, secondary (% gross)
SE_TER_ENRR           — School enrollment, tertiary (% gross)
SE_XPD_TOTL_GD_ZS     — Government expenditure on education (% of GDP)

## Health
SH_XPD_CHEX_GD_ZS    — Current health expenditure (% of GDP)
SH_DYN_MORT           — Under-5 mortality rate (per 1,000 live births)
SH_STA_MALN_ZS        — Malnutrition prevalence (% under 5)
SH_HIV_INCD           — Incidence of HIV (per 1,000 uninfected population)

## Environment
EN_ATM_CO2E_KT        — CO2 emissions (kt)
EN_ATM_CO2E_PC        — CO2 emissions (metric tons per capita)
EG_ELC_ACCS_ZS        — Access to electricity (% of population)
EG_USE_PCAP_KG_OE     — Energy use (kg of oil equivalent per capita)

## Finance & Trade
DT_DOD_DECT_CD        — External debt stocks, total (current US$)
BX_KLT_DINV_CD_WD     — FDI net inflows (BoP, current US$)
MS_MIL_XPND_GD_ZS    — Military expenditure (% of GDP)
TX_VAL_TECH_MF_ZS     — High-technology exports (% of manufactured exports)

## Technology
IT_NET_USER_ZS        — Individuals using the Internet (% of population)
IT_CEL_SETS_P2        — Mobile cellular subscriptions (per 100 people)
"""


def register_resources(mcp: FastMCP) -> None:
    @mcp.resource(
        uri="undata://api-guide",
        name="UNdata API Guide",
        description="SDMX REST API guide: endpoints, key formats, dataflows, and known limitations",
        mime_type="text/markdown",
    )
    async def api_guide() -> str:
        return _API_GUIDE

    @mcp.resource(
        uri="undata://country-codes",
        name="Country Codes",
        description="ISO-3 alpha country codes used in UNdata WDI and MDG dataflows",
        mime_type="text/plain",
    )
    async def country_codes() -> str:
        return _COUNTRY_CODES

    @mcp.resource(
        uri="undata://wdi-series-catalog",
        name="WDI Series Catalog",
        description="Common WDI series codes grouped by topic (economic, poverty, health, education, etc.)",
        mime_type="text/plain",
    )
    async def wdi_series_catalog() -> str:
        return _WDI_SERIES
