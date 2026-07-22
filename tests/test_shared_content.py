"""Guards that MCP and CLI serve the same shared content (no drift)."""

from undata_mcp.prompt_templates import PROMPTS, country_economic_analysis
from undata_mcp.reference import REFERENCES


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


class TestContentSharedWithMcp:
    def test_resource_registrar_uses_shared_text(self):
        # The MCP resource module imports the very same constants.
        from undata_mcp.resources import guides
        from undata_mcp import reference

        assert guides.API_GUIDE is reference.API_GUIDE
