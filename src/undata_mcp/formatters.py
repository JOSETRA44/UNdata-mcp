import csv
import io

# ------------------------------------------------------------------
# CSV parsing
# ------------------------------------------------------------------

def parse_csv_data(text: str) -> list[dict]:
    """Parse SDMX CSV response text into a list of row dicts.

    OBS_VALUE is coerced to float; non-numeric values become None.
    """
    if not text or not text.strip():
        return []
    reader = csv.DictReader(io.StringIO(text.strip()))
    rows = []
    for row in reader:
        obs = row.get("OBS_VALUE", "")
        try:
            row["OBS_VALUE"] = float(obs)
        except (ValueError, TypeError):
            row["OBS_VALUE"] = None
        rows.append(dict(row))
    return rows


# ------------------------------------------------------------------
# Dataflow metadata
# ------------------------------------------------------------------

def format_dataflows(raw: dict) -> list[dict]:
    """Parse /dataflow JSON → [{id, agency, name, version}] sorted by agency."""
    result = []
    refs = raw.get("references", {})
    if isinstance(refs, dict):
        for _urn, info in refs.items():
            if not isinstance(info, dict):
                continue
            result.append({
                "id": info.get("id", ""),
                "name": info.get("name", ""),
                "agency": info.get("agencyID", ""),
                "version": info.get("version", ""),
            })
    return sorted(result, key=lambda x: (x["agency"], x["id"]))


# ------------------------------------------------------------------
# WDI formatters
# ------------------------------------------------------------------

def format_wdi_data(
    rows: list[dict],
    series_filter: list[str] | None = None,
) -> dict:
    """Pivot WDI rows into {country: {series: {year: value}}} structure."""
    if not rows:
        return {"by_country": {}, "years_available": [], "series_available": [], "row_count": 0}

    by_country: dict[str, dict[str, dict[str, float | None]]] = {}

    for row in rows:
        country = row.get("REF_AREA", "")
        series = row.get("SERIES", "")
        year = row.get("TIME_PERIOD", "")
        value = row.get("OBS_VALUE")

        if series_filter and series not in series_filter:
            continue

        by_country.setdefault(country, {}).setdefault(series, {})[year] = value

    all_years = sorted({r.get("TIME_PERIOD", "") for r in rows})
    all_series = sorted({r.get("SERIES", "") for r in rows})

    return {
        "by_country": by_country,
        "years_available": all_years,
        "series_available": all_series,
        "row_count": len(rows),
    }


def format_wdi_latest(rows: list[dict]) -> dict:
    """For each (series, country) pair return the latest available value."""
    if not rows:
        return {}

    # {series: {country: (year, value)}}
    latest: dict[str, dict[str, tuple]] = {}

    for row in rows:
        series = row.get("SERIES", "")
        country = row.get("REF_AREA", "")
        year = row.get("TIME_PERIOD", "")
        value = row.get("OBS_VALUE")

        if value is None:
            continue

        latest.setdefault(series, {})
        current = latest[series].get(country)
        if current is None or year > current[0]:
            latest[series][country] = (year, value)

    return {
        series: {
            country: {"year": yr, "value": val}
            for country, (yr, val) in countries.items()
        }
        for series, countries in latest.items()
    }


# ------------------------------------------------------------------
# MDG formatter
# ------------------------------------------------------------------

def format_mdg_data(rows: list[dict]) -> dict:
    """Pivot MDG rows into {series: {unit, data: [{year, value, ...}]}} structure.

    UNIT is a dimension of the MDG dataflow, so one series can come back in
    several units. ``unit`` is the series' unit only when all its rows share
    it; otherwise it is ``None``, ``units`` lists them all and every entry
    carries its own ``unit``. (It used to be the first row's unit, which put
    values in other units under the wrong label.)
    """
    if not rows:
        return {"by_series": {}, "series_count": 0, "row_count": 0}

    by_series: dict[str, dict] = {}
    units_by_series: dict[str, set[str]] = {}
    for row in rows:
        units_by_series.setdefault(row.get("SERIES", ""), set()).add(row.get("UNIT", ""))

    for row in rows:
        series = row.get("SERIES", "")
        year = row.get("TIME_PERIOD", "")
        value = row.get("OBS_VALUE")
        unit = row.get("UNIT", "")
        sex = row.get("SEX", "")
        age = row.get("AGE_GROUP", "")
        location = row.get("LOCATION", "")
        units = units_by_series[series]

        if series not in by_series:
            by_series[series] = {
                "unit": unit if len(units) == 1 else None,
                "units": sorted(units),
                "data": [],
            }

        entry: dict = {"year": year, "value": value}
        if len(units) > 1:
            entry["unit"] = unit
        # Only include breakdown dims when they carry real information
        if sex and sex not in ("_T", ""):
            entry["sex"] = sex
        if age and age not in ("_T", ""):
            entry["age"] = age
        if location and location not in ("_T", ""):
            entry["location"] = location

        by_series[series]["data"].append(entry)

    for s in by_series.values():
        s["data"].sort(key=lambda x: x.get("year", ""))

    return {
        "by_series": by_series,
        "series_count": len(by_series),
        "row_count": len(rows),
    }
