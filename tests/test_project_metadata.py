"""The project name must be the same in pyproject.toml, docker-compose.yml and the README title.

The README must also keep the sections the portfolio standard asks for.
"""

from __future__ import annotations

import tomllib

import pytest

from support import PROJECT_NAME, REPO_ROOT

REQUIRED_README_SECTIONS = [
    "## Why",
    "## Quickstart",
    "## Tests",
    "## Design decisions and limits",
    "## License",
]


def test_pyproject_name_matches_repository() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["name"] == PROJECT_NAME


def test_compose_project_name_matches_repository(compose: dict) -> None:
    assert compose.get("name") == PROJECT_NAME


def test_trino_container_name_starts_with_project_name(trino_service: dict) -> None:
    assert trino_service["container_name"].startswith(f"{PROJECT_NAME}-")


def test_readme_title_matches_repository(readme: str) -> None:
    assert readme.splitlines()[0] == f"# {PROJECT_NAME}"


@pytest.mark.parametrize("heading", REQUIRED_README_SECTIONS)
def test_readme_has_required_section(readme: str, heading: str) -> None:
    assert heading in readme.splitlines(), f"README has no '{heading}' section"
