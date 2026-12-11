"""Trino server and password authenticator settings must match the README setup."""

from __future__ import annotations

from pathlib import PurePosixPath

from support import CONTAINER_EXTRA_DIR, EXTRA_CONFIG_DIR


def test_password_authentication_is_enabled(config_properties: dict[str, str]) -> None:
    assert config_properties["http-server.authentication.type"] == "PASSWORD"


def test_https_listener_is_enabled_on_a_valid_port(config_properties: dict[str, str]) -> None:
    assert config_properties["http-server.https.enabled"] == "true"
    assert 0 < int(config_properties["http-server.https.port"]) < 65536


def test_keystore_is_read_from_the_mounted_extra_directory(
    config_properties: dict[str, str], volume_mounts: dict
) -> None:
    keystore = PurePosixPath(config_properties["http-server.https.keystore.path"])
    assert PurePosixPath(CONTAINER_EXTRA_DIR) in keystore.parents
    host_keystore = volume_mounts[CONTAINER_EXTRA_DIR] / keystore.relative_to(CONTAINER_EXTRA_DIR)
    assert host_keystore == (EXTRA_CONFIG_DIR / "keystore.jks").resolve()


def test_readme_creates_keystore_where_config_expects_it(readme: str) -> None:
    assert "./trino/extra-config/keystore.jks" in readme


def test_keystore_password_comes_from_the_environment(config_properties: dict[str, str]) -> None:
    assert config_properties["http-server.https.keystore.key"] == "${ENV:TRINO_HTTPS_KEYSTORE_KEY}"


def test_shared_secret_comes_from_the_environment(config_properties: dict[str, str]) -> None:
    assert config_properties["internal-communication.shared-secret"] == "${ENV:TRINO_SHARED_SECRET}"


def test_password_authenticator_uses_the_file_backend(
    password_authenticator_properties: dict[str, str],
) -> None:
    assert password_authenticator_properties["password-authenticator.name"] == "file"
    password_file = PurePosixPath(password_authenticator_properties["file.password-file"])
    assert password_file.name == "password.db"
