"""The GitHub Actions workflow must run lint and tests, and pin every action to a commit SHA."""

from __future__ import annotations

import re
from collections.abc import Iterator

import yaml

from support import REPO_ROOT

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "tests.yml"
FULL_COMMIT_SHA = re.compile(r"[0-9a-f]{40}")


def _steps() -> Iterator[dict]:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    for job in workflow["jobs"].values():
        yield from job["steps"]


def test_every_action_is_pinned_to_a_full_commit_sha() -> None:
    references = [step["uses"] for step in _steps() if "uses" in step]
    assert references, "the workflow uses no actions"
    for reference in references:
        _, _, ref = reference.partition("@")
        assert FULL_COMMIT_SHA.fullmatch(ref), f"{reference} is not pinned to a full commit SHA"


def test_workflow_runs_lint_and_tests() -> None:
    commands = "\n".join(step.get("run", "") for step in _steps())
    assert "ruff check" in commands
    assert "ruff format --check" in commands
    assert "pytest" in commands
