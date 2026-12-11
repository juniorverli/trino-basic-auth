"""sample.env is the template users copy to .env; it must define the secrets with empty values."""

from __future__ import annotations

import pytest


@pytest.mark.parametrize("name", ["TRINO_SHARED_SECRET", "TRINO_HTTPS_KEYSTORE_KEY"])
def test_sample_env_defines_secret_with_empty_value(sample_env: dict[str, str], name: str) -> None:
    assert name in sample_env, f"sample.env does not define {name}"
    assert sample_env[name] == "", f"{name} must be empty in sample.env"


def test_every_sample_env_variable_is_passed_to_the_container(
    sample_env: dict[str, str], trino_environment: dict[str, str]
) -> None:
    assert set(sample_env) <= set(trino_environment)
