"""Shared fixtures for the static configuration checks.

The fixtures only read files in this repository. Nothing here starts Docker,
opens a network connection or needs credentials. Tests marked ``integration``
talk to a live Trino and run only when ``--run-integration`` is passed.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from support import (
    CONFIG_DIR,
    REPO_ROOT,
    parse_env_file,
    parse_properties,
)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="run tests marked 'integration' against a live Trino",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--run-integration"):
        return
    skip = pytest.mark.skip(reason="integration test; pass --run-integration to run it")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def readme() -> str:
    return (REPO_ROOT / "README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def compose() -> dict:
    return yaml.safe_load((REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def trino_service(compose: dict) -> dict:
    return compose["services"]["trino"]


@pytest.fixture(scope="session")
def trino_environment(trino_service: dict) -> dict[str, str]:
    """The service's environment as a mapping, whether written as a list or a mapping."""
    environment = trino_service.get("environment", {})
    if isinstance(environment, dict):
        return {key: "" if value is None else str(value) for key, value in environment.items()}
    result: dict[str, str] = {}
    for entry in environment:
        key, _, value = str(entry).partition("=")
        result[key] = value
    return result


@pytest.fixture(scope="session")
def volume_mounts(trino_service: dict) -> dict[str, Path]:
    """Map each container path in the service's bind mounts to its resolved host path."""
    mounts: dict[str, Path] = {}
    for entry in trino_service.get("volumes", []):
        parts = str(entry).split(":")
        if len(parts) < 2:
            raise ValueError(f"unsupported volume entry: {entry!r}")
        host, container = parts[0], parts[1]
        mounts[container] = (REPO_ROOT / host).resolve()
    return mounts


@pytest.fixture(scope="session")
def config_properties() -> dict[str, str]:
    return parse_properties((CONFIG_DIR / "config.properties").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def password_authenticator_properties() -> dict[str, str]:
    text = (CONFIG_DIR / "password-authenticator.properties").read_text(encoding="utf-8")
    return parse_properties(text)


@pytest.fixture(scope="session")
def sample_env() -> dict[str, str]:
    return parse_env_file((REPO_ROOT / "sample.env").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def git() -> Callable[..., subprocess.CompletedProcess]:
    """Run git inside the repository. Skips the test if this is not a git checkout."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    inside = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        pytest.skip("not a git checkout, so git-ignore checks cannot run")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    return run
