import pytest

from undata_mcp.registry import DATAFLOWS, build_key, resolve


class TestBuildKey:
    def test_wdi_ref_area(self):
        spec = DATAFLOWS["DF_UNDATA_WDI"]
        assert build_key(spec, ref_area="PER") == "A..PER"

    def test_wdi_uppercases_ref_area(self):
        spec = DATAFLOWS["DF_UNDATA_WDI"]
        assert build_key(spec, ref_area="per") == "A..PER"

    def test_wdi_with_series(self):
        spec = DATAFLOWS["DF_UNDATA_WDI"]
        assert build_key(spec, ref_area="PER", series="NY_GDP") == "A.NY_GDP.PER"

    def test_wdi_all_countries(self):
        spec = DATAFLOWS["DF_UNDATA_WDI"]
        assert build_key(spec) == "A.."

    def test_mdg_ref_area_matches_original(self):
        # The original hand-built key was "......PER.." — reproduce it exactly.
        spec = DATAFLOWS["DF_UNDATA_MDG"]
        assert build_key(spec, ref_area="PER") == "......PER.."

    def test_explicit_dimension_override(self):
        spec = DATAFLOWS["DF_UNDATA_MDG"]
        key = build_key(spec, ref_area="PER", SEX="F")
        # SEX is the 6th dimension (index 5)
        assert key.split(".")[5] == "F"


class TestResolve:
    def test_resolve_by_id(self):
        assert resolve("DF_UNDATA_WDI").id == "DF_UNDATA_WDI"

    def test_resolve_by_alias(self):
        assert resolve("wdi").id == "DF_UNDATA_WDI"
        assert resolve("mdg").id == "DF_UNDATA_MDG"

    def test_alias_case_insensitive(self):
        assert resolve("WDI").id == "DF_UNDATA_WDI"

    def test_unknown_returns_none(self):
        assert resolve("DF_DOES_NOT_EXIST") is None


class TestRegistryMatchesDsd:
    """Dimension order copied from each DSD on 2026-12-11 (see test_live_api.py)."""

    def test_unfccc_uses_indicator_and_four_dimensions(self):
        spec = DATAFLOWS["DF_UNData_UNFCC"]
        # The old 3-dimension key "A..PER" got HTTP 422 "expecting 4 got 3".
        assert build_key(spec, ref_area="PER") == "A..PER."
        assert build_key(spec, ref_area="PER", series="EN_X") == "A.EN_X.PER."

    def test_energy_has_no_series_dimension(self):
        spec = DATAFLOWS["DF_UNDATA_ENERGY"]
        assert build_key(spec, ref_area="604") == "A.604.."
        with pytest.raises(ValueError, match="no series dimension"):
            build_key(spec, series="X")

    def test_energy_balance_has_no_freq_dimension(self):
        spec = DATAFLOWS["DF_UNData_EnergyBalance"]
        assert build_key(spec, ref_area="604") == "604..."
        with pytest.raises(ValueError, match="no frequency dimension"):
            build_key(spec, freq="A")

    def test_sdg_dimension_count(self):
        assert len(DATAFLOWS["DF_SDG_GLH"].dimensions) == 15

    def test_unknown_dimension_is_rejected_not_dropped(self):
        spec = DATAFLOWS["DF_UNDATA_WDI"]
        with pytest.raises(ValueError, match="SEX"):
            build_key(spec, ref_area="PER", SEX="F")

    def test_every_dimension_name_is_unique(self):
        for spec in DATAFLOWS.values():
            assert len(set(spec.dimensions)) == len(spec.dimensions), spec.id
            assert spec.ref_area_dim in spec.dimensions, spec.id
            if spec.series_dim:
                assert spec.series_dim in spec.dimensions, spec.id
            if spec.freq_dim:
                assert spec.freq_dim in spec.dimensions, spec.id
