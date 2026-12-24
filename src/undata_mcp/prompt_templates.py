"""Prompt templates shared by MCP prompts and the CLI.

Each function returns the prompt text. ``prompts/analysis.py`` registers them as
MCP prompts; the CLI's ``prompt`` command prints them so a human or an external
AI agent can reuse the exact same guided workflows.
"""

from __future__ import annotations


def country_economic_analysis(country: str, year: str = "2022") -> str:
    return f"""Analyze the economic and social situation of {country} using UNdata World Development Indicators.

Steps:
1. Call `undata_get_country_profile` for country='{country}', year='{year}'
2. Identify key indicators:
   - Economic: NY_GDP_PCAP_CD (GDP per capita), NY_GDP_MKTP_KD_ZG (GDP growth), FP_CPI_TOTL_ZG (inflation)
   - Poverty: SI_POV_DDAY (international poverty line), SI_POV_GINI (Gini), SI_POV_NAHC (national poverty line)
   - Health: SP_DYN_LE00_IN (life expectancy), SH_DYN_MORT (under-5 mortality)
   - Education: SE_ADT_LITR_ZS (literacy), SE_PRM_ENRR (primary enrollment)
   - Population: SP_POP_TOTL (total), SP_POP_GROW (growth rate)
3. For time-series trends, call `undata_get_wdi_data` with start_year='2010', end_year='{year}'
4. Structure the report:
   ## Economic Overview
   ## Social Indicators
   ## Trends (2010–{year})
   ## Key Challenges & Strengths

Country ISO-3: {country}
Reference year: {year}"""


def development_goals_progress(country: str) -> str:
    return f"""Analyze {country}'s progress on the Millennium Development Goals using UNdata MDG data.

Steps:
1. Call `undata_get_mdg_data` for country='{country}' (no year filter — get the full available range)
2. For each MDG goal area, find the relevant series:
   - Goal 1 (Poverty & Hunger): series starting with '1_'
   - Goal 2 (Education): series starting with '2_'
   - Goal 3 (Gender Equality): series starting with '3_'
   - Goal 4 (Child Health): series starting with '4_'
   - Goal 5 (Maternal Health): series starting with '5_'
   - Goal 6 (HIV/AIDS, Malaria): series starting with '6_'
   - Goal 7 (Environment): series starting with '7_'
3. For each goal with data: show value in 2000 and latest available year
4. Calculate progress direction (improving/worsening/stable)
5. Summary table: Goal | 2000 baseline | Latest | Trend | Assessment

Country: {country} (ISO-3 code)"""


def compare_countries(country: str, focus: str = "gdp poverty health education") -> str:
    country_list = [c.strip().upper() for c in country.split(",")]
    return f"""Compare the following countries on key development indicators using UNdata WDI data.

Countries: {", ".join(country_list)}
Focus areas: {focus}

Steps:
1. For each country in [{", ".join(country_list)}], call `undata_search_wdi_series` with keyword from focus areas
2. Identify a common set of series codes available across all countries
3. Call `undata_get_wdi_data` for each country with start_year='2018', end_year='2023'
4. Build a comparison table using the same year (prefer 2022 or latest available):

| Indicator | {" | ".join(country_list)} |
|-----------|{"---|" * len(country_list)}

Key indicators to include (use latest available year for each):
- GDP per capita PPP (NY_GDP_PCAP_PP_CD)
- GDP growth % (NY_GDP_MKTP_KD_ZG)
- Poverty rate at the international poverty line (SI_POV_DDAY)
- Gini coefficient (SI_POV_GINI)
- Life expectancy (SP_DYN_LE00_IN)
- Primary school enrollment (SE_PRM_ENRR)
- Internet users per 100 people (IT_NET_USER_P2)

5. Narrative: similarities, key differences, regional context"""


# name -> (callable, description, param hints). Shared registry for both interfaces.
PROMPTS: dict[str, dict] = {
    "country_economic_analysis": {
        "fn": country_economic_analysis,
        "description": "Comprehensive economic and social analysis of a country using WDI",
        "params": {"country": "ISO-3 code (required)", "year": "default 2022"},
    },
    "development_goals_progress": {
        "fn": development_goals_progress,
        "description": "Analyze a country's MDG progress",
        "params": {"country": "ISO-3 code (required)"},
    },
    "compare_countries": {
        "fn": compare_countries,
        "description": "Compare multiple countries on WDI indicators",
        "params": {
            "country": "comma-separated ISO-3 codes, e.g. PER,COL,BRA",
            "focus": "focus areas, default 'gdp poverty health education'",
        },
    },
}
