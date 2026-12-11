"""Paths, container mount points and file parsers shared by the static checks.

Nothing in this module touches the network or Docker.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# The repository name. It must match the project name in pyproject.toml, the compose
# project name and the README title.
PROJECT_NAME = "trino-basic-auth-lab"
CONFIG_DIR = REPO_ROOT / "trino" / "config"
EXTRA_CONFIG_DIR = REPO_ROOT / "trino" / "extra-config"

# Container paths that docker-compose.yml mounts the host directories onto.
# /etc/trino is the default configuration directory of the Trino image.
CONTAINER_CONFIG_DIR = "/etc/trino"
CONTAINER_EXTRA_DIR = "/etc/extra/trino-config"


def parse_properties(text: str) -> dict[str, str]:
    """Parse a Java-style ``key=value`` properties file.

    Blank lines and lines starting with ``#`` or ``!`` are ignored. Duplicate
    keys are rejected, because Trino would silently keep only the last one.
    """
    result: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith(("#", "!")):
            continue
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key:
            raise ValueError(f"line {number} is not a key=value pair: {raw!r}")
        if key in result:
            raise ValueError(f"line {number} repeats the key {key!r}")
        result[key] = value.strip()
    return result


def parse_env_file(text: str) -> dict[str, str]:
    """Parse a dotenv-style file. One pair of surrounding quotes is removed from values."""
    result: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key:
            raise ValueError(f"line {number} is not a KEY=VALUE pair: {raw!r}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        result[key] = value
    return result
