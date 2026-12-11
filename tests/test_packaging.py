"""Keep server.json, pyproject.toml and the README consistent.

The MCP Registry verifies a PyPI package by looking for
``mcp-name: <server.json name>`` in the README that PyPI shows, and it
rejects descriptions over 100 characters. Bumping the version in one file but
not the others would publish a server.json pointing at the wrong release.
Schema validation against the official JSON Schema runs in CI (it needs
network access); these checks are the offline, project-specific rules.
"""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
PROJECT = PYPROJECT["project"]
SERVER = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
README = (ROOT / PROJECT["readme"]).read_text(encoding="utf-8")


def _pypi_package() -> dict:
    pkgs = [p for p in SERVER["packages"] if p["registryType"] == "pypi"]
    assert len(pkgs) == 1
    return pkgs[0]


def test_name_is_github_namespace_of_the_repository():
    owner_repo = SERVER["repository"]["url"].removeprefix("https://github.com/")
    owner = owner_repo.split("/")[0]
    assert re.fullmatch(r"[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+", SERVER["name"])
    assert SERVER["name"].startswith(f"io.github.{owner}/")


def test_description_fits_registry_limit():
    assert 1 <= len(SERVER["description"]) <= 100


def test_versions_match_pyproject():
    assert SERVER["version"] == PROJECT["version"]
    assert _pypi_package()["version"] == PROJECT["version"]


def test_package_identifier_is_the_pyproject_name():
    assert _pypi_package()["identifier"] == PROJECT["name"]


def test_uvx_runs_the_mcp_server():
    # `uvx undata-mcp` runs the console script named like the package.
    pkg = _pypi_package()
    assert pkg["transport"] == {"type": "stdio"}
    assert PROJECT["scripts"][pkg["identifier"]] == "undata_mcp.server:main"


def test_readme_declares_mcp_name_with_a_boundary():
    # Registry rule: the token must be followed by whitespace, a tag or "-->".
    pattern = re.escape(f"mcp-name: {SERVER['name']}") + r"(?=\s|<|-->|$)"
    assert re.search(pattern, README, flags=re.MULTILINE)


def test_repository_url_matches_project_urls():
    assert SERVER["repository"]["url"] == PROJECT["urls"]["Source"]


def test_readme_credits_the_author():
    author = PROJECT["authors"][0]["name"]
    assert author in README
    assert "https://github.com/JOSETRA44" in README
