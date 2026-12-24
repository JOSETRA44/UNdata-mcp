import pytest

from undata_mcp.formatters import (
    format_dataflows,
    format_mdg_data,
    format_wdi_data,
    format_wdi_latest,
    parse_csv_data,
)

_WDI_CSV = """DATAFLOW,FREQ,SERIES,REF_AREA,TIME_PERIOD,OBS_VALUE,UNIT_MULT,UNIT_MEASURE,OBS_STATUS
WB:DF_UNDATA_WDI(1.6),A,NY_GDP_PCAP_CD,PER,2020,6027.11,0,,
WB:DF_UNDATA_WDI(1.6),A,NY_GDP_PCAP_CD,PER,2022,6814.35,0,,
WB:DF_UNDATA_WDI(1.6),A,SI_POV_GINI,PER,2022,40.2,0,,
WB:DF_UNDATA_WDI(1.6),A,SP_POP_TOTL,PER,2022,32971846.0,0,,"""

_MDG_CSV = """DATAFLOW,FREQ,SERIES,UNIT,LOCATION,AGE_GROUP,SEX,REF_AREA,SOURCE_TYPE,TIME_PERIOD,OBS_VALUE
IAEG:DF_UNDATA_MDG(1.2),A,1_1,_T,_T,_T,_T,PER,_T,2015,10.5
IAEG:DF_UNDATA_MDG(1.2),A,1_1,_T,_T,_T,_T,PER,_T,2018,7.2
IAEG:DF_UNDATA_MDG(1.2),A,2_1,_T,_T,_T,MLE,PER,_T,2015,95.3"""

_DATAFLOWS_JSON = {
    "resources": [],
    "references": {
        "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=WB:DF_UNDATA_WDI(1.6)": {
            "id": "DF_UNDATA_WDI",
            "name": "World Development Indicators",
            "agencyID": "WB",
            "version": "1.6",
        },
        "urn:sdmx:org.sdmx.infomodel.datastructure.Dataflow=IAEG:DF_UNDATA_MDG(1.2)": {
            "id": "DF_UNDATA_MDG",
            "name": "Millennium Development Goals",
            "agencyID": "IAEG",
            "version": "1.2",
        },
    },
}


class TestParseCsvData:
    def test_parses_rows(self):
        rows = parse_csv_data(_WDI_CSV)
        assert len(rows) == 4

    def test_obs_value_is_float(self):
        rows = parse_csv_data(_WDI_CSV)
        assert isinstance(rows[0]["OBS_VALUE"], float)
        assert rows[0]["OBS_VALUE"] == pytest.approx(6027.11)

    def test_empty_string_returns_empty(self):
        assert parse_csv_data("") == []

    def test_whitespace_only_returns_empty(self):
        assert parse_csv_data("   \n  ") == []

    def test_invalid_obs_value_becomes_none(self):
        csv_text = "DATAFLOW,SERIES,OBS_VALUE\nA,B,N/A"
        rows = parse_csv_data(csv_text)
        assert rows[0]["OBS_VALUE"] is None

    def test_missing_obs_value_becomes_none(self):
        csv_text = "DATAFLOW,SERIES,OBS_VALUE\nA,B,"
        rows = parse_csv_data(csv_text)
        assert rows[0]["OBS_VALUE"] is None


class TestFormatDataflows:
    def test_count(self):
        flows = format_dataflows(_DATAFLOWS_JSON)
        assert len(flows) == 2

    def test_ids_present(self):
        flows = format_dataflows(_DATAFLOWS_JSON)
        ids = {f["id"] for f in flows}
        assert "DF_UNDATA_WDI" in ids
        assert "DF_UNDATA_MDG" in ids

    def test_sorted_by_agency(self):
        flows = format_dataflows(_DATAFLOWS_JSON)
        agencies = [f["agency"] for f in flows]
        assert agencies == sorted(agencies)

    def test_empty_references(self):
        assert format_dataflows({"references": {}}) == []

    def test_non_dict_value_skipped(self):
        raw = {"references": {"urn:x": "not-a-dict"}}
        assert format_dataflows(raw) == []


class TestFormatWdiData:
    def test_row_count(self):
        rows = parse_csv_data(_WDI_CSV)
        result = format_wdi_data(rows)
        assert result["row_count"] == 4

    def test_series_available(self):
        rows = parse_csv_data(_WDI_CSV)
        result = format_wdi_data(rows)
        assert "NY_GDP_PCAP_CD" in result["series_available"]

    def test_value_by_year(self):
        rows = parse_csv_data(_WDI_CSV)
        result = format_wdi_data(rows)
        assert result["by_country"]["PER"]["NY_GDP_PCAP_CD"]["2022"] == pytest.approx(6814.35)

    def test_series_filter_excludes(self):
        rows = parse_csv_data(_WDI_CSV)
        result = format_wdi_data(rows, series_filter=["NY_GDP_PCAP_CD"])
        assert "SI_POV_GINI" not in result["by_country"]["PER"]
        assert "NY_GDP_PCAP_CD" in result["by_country"]["PER"]

    def test_empty_rows(self):
        result = format_wdi_data([])
        assert result["row_count"] == 0
        assert result["by_country"] == {}


class TestFormatWdiLatest:
    def test_picks_latest_year(self):
        rows = parse_csv_data(_WDI_CSV)
        result = format_wdi_latest(rows)
        # 2022 > 2020, so 2022 value should be selected
        assert result["NY_GDP_PCAP_CD"]["PER"]["year"] == "2022"
        assert result["NY_GDP_PCAP_CD"]["PER"]["value"] == pytest.approx(6814.35)

    def test_empty_rows(self):
        assert format_wdi_latest([]) == {}

    def test_none_obs_value_skipped(self):
        csv_text = "DATAFLOW,FREQ,SERIES,REF_AREA,TIME_PERIOD,OBS_VALUE\nA,A,GDP,PER,2022,"
        rows = parse_csv_data(csv_text)
        result = format_wdi_latest(rows)
        # No valid numeric value — series should not appear
        assert "GDP" not in result


class TestFormatMdgData:
    def test_series_count(self):
        rows = parse_csv_data(_MDG_CSV)
        result = format_mdg_data(rows)
        assert result["series_count"] == 2

    def test_data_sorted_by_year(self):
        rows = parse_csv_data(_MDG_CSV)
        result = format_mdg_data(rows)
        years = [d["year"] for d in result["by_series"]["1_1"]["data"]]
        assert years == sorted(years)

    def test_sex_dimension_included_when_meaningful(self):
        rows = parse_csv_data(_MDG_CSV)
        result = format_mdg_data(rows)
        # series 2_1 has SEX=MLE (not _T), should appear in entry
        entry = result["by_series"]["2_1"]["data"][0]
        assert entry.get("sex") == "MLE"

    def test_generic_dimension_excluded(self):
        rows = parse_csv_data(_MDG_CSV)
        result = format_mdg_data(rows)
        # series 1_1 has SEX=_T (generic), should NOT appear
        entry = result["by_series"]["1_1"]["data"][0]
        assert "sex" not in entry

    def test_empty_rows(self):
        result = format_mdg_data([])
        assert result["series_count"] == 0
        assert result["row_count"] == 0

    def test_single_unit_is_reported_at_series_level(self):
        result = format_mdg_data(parse_csv_data(_MDG_CSV))
        assert result["by_series"]["1_1"]["unit"] == "_T"
        assert "unit" not in result["by_series"]["1_1"]["data"][0]

    def test_mixed_units_are_not_labelled_with_the_first_one(self):
        # Regression: the series-level unit was the first row's, so the
        # NUMBER observation below was shown as a percentage.
        csv_text = (
            "DATAFLOW,FREQ,SERIES,UNIT,LOCATION,AGE_GROUP,SEX,REF_AREA,SOURCE_TYPE,"
            "TIME_PERIOD,OBS_VALUE\n"
            "IAEG:DF_UNDATA_MDG(1.2),A,6_1,PT,_T,_T,_T,PER,_T,2010,0.4\n"
            "IAEG:DF_UNDATA_MDG(1.2),A,6_1,NUMBER,_T,_T,_T,PER,_T,2010,65000\n"
        )
        info = format_mdg_data(parse_csv_data(csv_text))["by_series"]["6_1"]
        assert info["unit"] is None
        assert info["units"] == ["NUMBER", "PT"]
        assert {(d["unit"], d["value"]) for d in info["data"]} == {
            ("PT", 0.4),
            ("NUMBER", 65000.0),
        }
