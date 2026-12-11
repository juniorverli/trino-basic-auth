"""docker-compose.yml must publish the HTTPS port and mount what the Trino config expects."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from support import CONFIG_DIR, CONTAINER_CONFIG_DIR, CONTAINER_EXTRA_DIR, EXTRA_CONFIG_DIR

PORT_MAPPING = re.compile(r"(?:[\d.]+:)?(\d+):(\d+)")
ENV_REFERENCE = re.compile(r"\$\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}")


def published_ports(service: dict) -> dict[int, int]:
    """Map each published host port to its container port. Only the short form is supported."""
    mappings: dict[int, int] = {}
    for entry in service.get("ports", []):
        match = PORT_MAPPING.fullmatch(str(entry))
        if match is None:
            raise ValueError(f"unsupported ports entry, expected [IP:]HOST:CONTAINER: {entry!r}")
        mappings[int(match.group(1))] = int(match.group(2))
    return mappings


def test_published_ports_are_bound_to_loopback_only(trino_service: dict) -> None:
    for entry in trino_service.get("ports", []):
        assert str(entry).startswith("127.0.0.1:"), (
            f"port {entry!r} is published on all host interfaces; bind it to 127.0.0.1"
        )


def test_compose_file_defines_trino_service(compose: dict) -> None:
    assert "trino" in compose["services"]


def test_trino_image_is_pinned_to_an_exact_release(trino_service: dict) -> None:
    assert re.fullmatch(r"trinodb/trino:\d+", str(trino_service["image"])), (
        "the image must name an exact Trino release, not a floating tag such as latest"
    )


def test_readme_https_url_uses_a_published_port(readme: str, trino_service: dict) -> None:
    match = re.search(r"https://localhost:(\d+)", readme)
    assert match, "README does not show an https://localhost:<port> URL"
    readme_port = int(match.group(1))
    assert readme_port in published_ports(trino_service), (
        f"README uses port {readme_port}, which docker-compose.yml does not publish"
    )


def test_published_port_maps_to_trino_https_listener(
    readme: str, trino_service: dict, config_properties: dict[str, str]
) -> None:
    readme_port = int(re.search(r"https://localhost:(\d+)", readme).group(1))
    https_port = int(config_properties["http-server.https.port"])
    assert published_ports(trino_service)[readme_port] == https_port


def test_config_directory_is_mounted_where_trino_reads_it(volume_mounts: dict) -> None:
    assert volume_mounts.get(CONTAINER_CONFIG_DIR) == CONFIG_DIR.resolve()


def test_extra_config_directory_is_mounted(volume_mounts: dict) -> None:
    assert volume_mounts.get(CONTAINER_EXTRA_DIR) == EXTRA_CONFIG_DIR.resolve()


def test_password_file_is_inside_the_mounted_directory(
    password_authenticator_properties: dict[str, str], volume_mounts: dict
) -> None:
    password_file = PurePosixPath(password_authenticator_properties["file.password-file"])
    mount_point = PurePosixPath(CONTAINER_EXTRA_DIR)
    assert mount_point in password_file.parents, (
        f"file.password-file {password_file} is outside the mounted {mount_point}"
    )
    host_file = volume_mounts[CONTAINER_EXTRA_DIR] / password_file.relative_to(mount_point)
    assert host_file == (EXTRA_CONFIG_DIR / "password.db").resolve()


def test_readme_creates_password_file_where_compose_mounts_it(readme: str) -> None:
    assert "./trino/extra-config/password.db" in readme


def test_compose_passes_secrets_from_the_environment_file(
    trino_environment: dict[str, str],
) -> None:
    for name in ("TRINO_SHARED_SECRET", "TRINO_HTTPS_KEYSTORE_KEY"):
        assert trino_environment.get(name) == f"${{{name}}}", (
            f"{name} must be passed through from the host environment"
        )


def test_every_env_reference_in_config_is_passed_to_the_container(
    config_properties: dict[str, str], trino_environment: dict[str, str], sample_env: dict[str, str]
) -> None:
    references = {
        name for value in config_properties.values() for name in ENV_REFERENCE.findall(value)
    }
    assert {"TRINO_SHARED_SECRET", "TRINO_HTTPS_KEYSTORE_KEY"} <= references
    assert references <= set(trino_environment), "config reads variables compose does not pass"
    assert references <= set(sample_env), "config reads variables that sample.env does not define"
