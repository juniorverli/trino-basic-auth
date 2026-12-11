"""Live checks against a running Trino. Opt-in: run with ``pytest --run-integration``.

Environment variables:
  TRINO_URL       base URL (default: https://localhost:8443)
  TRINO_USER      user name (default: admin)
  TRINO_PASSWORD  password of TRINO_USER (required; the tests are skipped without it)

The README setup uses a self-signed certificate, so certificate checks are disabled.
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import urllib.error
import urllib.request

import pytest

pytestmark = pytest.mark.integration

BASE_URL = os.environ.get("TRINO_URL", "https://localhost:8443").rstrip("/")
USER = os.environ.get("TRINO_USER", "admin")
PASSWORD = os.environ.get("TRINO_PASSWORD")


def _tls_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def _request(
    url: str, *, data: bytes | None = None, auth: str | None = None
) -> tuple[int, dict | None]:
    request = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if auth is not None:
        request.add_header("Authorization", auth)
        request.add_header("X-Trino-User", USER)
    try:
        with urllib.request.urlopen(request, context=_tls_context(), timeout=30) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, None


def test_anonymous_statement_is_rejected() -> None:
    status, _ = _request(f"{BASE_URL}/v1/statement", data=b"SELECT 1")
    assert status == 401


@pytest.fixture
def basic_auth() -> str:
    if not PASSWORD:
        pytest.skip("TRINO_PASSWORD is not set")
    token = base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
    return f"Basic {token}"


def test_authenticated_query_returns_rows(basic_auth: str) -> None:
    status, body = _request(f"{BASE_URL}/v1/statement", data=b"SELECT 1", auth=basic_auth)
    assert status == 200
    rows: list = []
    for _ in range(1000):
        assert body is not None and "error" not in body, body and body.get("error")
        rows.extend(body.get("data", []))
        next_uri = body.get("nextUri")
        if not next_uri:
            break
        _, body = _request(next_uri, auth=basic_auth)
    else:
        pytest.fail("query did not finish within 1000 polls")
    assert rows == [[1]]
