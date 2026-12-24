"""Guards that MCP and CLI serve the same shared content (no drift)."""

import json
import re
from pathlib import Path

from undata_mcp.prompt_templates import PROMPTS, country_economic_analysis
from undata_mcp.reference import REFERENCES, WDI_CATALOG


class TestReferences:
    def test_three_references(self):
        assert set(REFERENCES) == {"guide", "countries", "catalog"}

    def test_each_has_text_and_uri(self):
        for ref in REFERENCES.values():
            assert ref["text"].strip()
            assert ref["uri"].startswith("undata://")

    def test_guide_is_markdown(self):
        assert REFERENCES["guide"]["mime"] == "text/markdown"


class TestPrompts:
    def test_three_prompts(self):
        assert set(PROMPTS) == {
            "country_economic_analysis",
            "development_goals_progress",
            "compare_countries",
        }

    def test_prompt_renders_country(self):
        text = country_economic_analysis("PER", "2021")
        assert "PER" in text and "2021" in text

    def test_registry_callables_run(self):
        # Every registered prompt must be callable with a country argument.
        for meta in PROMPTS.values():
            out = meta["fn"]("PER")
            assert isinstance(out, str) and out


_SNAPSHOT = json.loads(
    (Path(__file__).parent / "data" / "wdi_series_names.json").read_text(encoding="utf-8")
)
# Names in UNdata's CL_SERIES_WDI codelist, recorded from the live API on the
# date in the file; ``null`` means the code is not in the codelist at all.
OFFICIAL_NAMES: dict[str, str | None] = _SNAPSHOT["names"]


class TestWdiCatalogMatchesUNdata:
    def test_every_catalog_code_exists_on_undata(self):
        # Regression: SH_XPD_CHEX_GD_ZS, SH_HIV_INCD and IT_NET_USER_ZS are
        # newer World Bank codes that UNdata's WDI copy does not have.
        missing = [c for _, c, _ in WDI_CATALOG if OFFICIAL_NAMES.get(c) is None]
        assert not missing

    def test_catalog_names_are_undata_official_names(self):
        # Regression: our own labels drifted from UNdata's, e.g. SI_POV_DDAY
        # said "$2.15/day" while UNdata's series is "$1.25 a day (PPP)".
        wrong = {c: (n, OFFICIAL_NAMES.get(c)) for _, c, n in WDI_CATALOG
                 if n != OFFICIAL_NAMES.get(c)}
        assert not wrong

    def test_prompts_only_name_series_in_the_catalog(self):
        catalog_codes = {c for _, c, _ in WDI_CATALOG}
        for meta in PROMPTS.values():
            codes = set(re.findall(r"\b[A-Z]{2}_[A-Z0-9_]+\b", meta["fn"]("PER")))
            assert codes <= catalog_codes, codes - catalog_codes


class TestNoUnverifiedClaims:
    """Regressions for statements that were not true, or not checkable."""

    def test_poverty_line_is_not_misstated(self):
        # SI_POV_DDAY was labelled "$2.15/day"; on UNdata it is "$1.25 a day".
        texts = [REFERENCES["catalog"]["text"]] + [m["fn"]("PER") for m in PROMPTS.values()]
        for text in texts:
            assert "$2.15" not in text

    def test_guide_dates_its_dataflow_count_and_points_to_the_live_list(self):
        # "15 total" was true on 2026-12-24 but read as timeless, above a
        # table of only 8; the count can drift, the live list cannot.
        guide = REFERENCES["guide"]["text"]
        assert "15 dataflows on 2026-12-24" in guide
        assert "undata_list_dataflows" in guide


class TestContentSharedWithMcp:
    def test_resource_registrar_uses_shared_text(self):
        # The MCP resource module imports the very same constants.
        from undata_mcp import reference
        from undata_mcp.resources import guides

        assert guides.API_GUIDE is reference.API_GUIDE
