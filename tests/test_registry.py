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
