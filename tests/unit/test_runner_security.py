import asyncio
import json

import pytest

import runner_app.app as runner_app_module
from runner_app.app import _cors_origins, create_app
from runner_app.security import RunnerSecuritySettings


def _request(
    application,
    path: str,
    *,
    method: str = "GET",
    headers: list[tuple[bytes, bytes]] | None = None,
    body: bytes = b"",
) -> tuple[int, dict[str, str], bytes]:
    async def run_request():
        messages = []
        request_received = False

        async def receive():
            nonlocal request_received
            if not request_received:
                request_received = True
                return {
                    "type": "http.request",
                    "body": body,
                    "more_body": False,
                }
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "scheme": "https",
            "method": method,
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "root_path": "",
            "headers": headers or [],
            "client": ("127.0.0.1", 50000),
            "server": ("runner.local", 443),
        }
        await application(scope, receive, send)
        return messages

    messages = asyncio.run(run_request())
    start = next(message for message in messages if message["type"] == "http.response.start")
    response_body = b"".join(
        message.get("body", b"")
        for message in messages
        if message["type"] == "http.response.body"
    )
    response_headers = {
        key.decode("latin-1").lower(): value.decode("latin-1")
        for key, value in start["headers"]
    }
    return start["status"], response_headers, response_body


def _production_settings() -> RunnerSecuritySettings:
    return RunnerSecuritySettings(
        environment="production",
        api_token="runner-token-123456789",
    )


def test_production_rejects_missing_api_token():
    settings = RunnerSecuritySettings(environment="production", api_token="")

    with pytest.raises(RuntimeError, match="obligatorio"):
        create_app(settings)


def test_protected_api_rejects_request_without_token():
    application = create_app(_production_settings())

    status, headers, body = _request(application, "/api/modules")

    assert status == 401
    assert json.loads(body) == {"detail": "Autenticacion requerida"}
    assert headers["www-authenticate"] == "Bearer"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["cache-control"] == "no-store"
    assert headers["strict-transport-security"] == "max-age=31536000"
    assert "default-src 'self'" in headers["content-security-policy"]


def test_protected_api_accepts_bearer_token():
    application = create_app(_production_settings())
    headers = [(b"authorization", b"Bearer runner-token-123456789")]

    status, _, body = _request(application, "/api/modules", headers=headers)

    assert status == 200
    assert isinstance(json.loads(body), list)


def test_unknown_api_route_returns_json_404_instead_of_frontend():
    application = create_app(_production_settings())
    headers = [(b"authorization", b"Bearer runner-token-123456789")]

    status, response_headers, body = _request(
        application,
        "/api/not-a-real-route",
        headers=headers,
    )

    assert status == 404
    assert response_headers["content-type"].startswith("application/json")
    assert json.loads(body) == {"detail": "Ruta no encontrada"}


def test_health_reports_when_authentication_is_required():
    application = create_app(_production_settings())

    status, _, body = _request(application, "/health")

    payload = json.loads(body)
    assert status == 200
    assert payload["status"] == "ok"
    assert payload["auth_required"] is True
    assert payload["authenticated"] is False
    assert payload["environment"] == "production"


def test_valid_session_sets_secure_http_only_cookie():
    application = create_app(_production_settings())
    payload = json.dumps({"token": "runner-token-123456789"}).encode("utf-8")
    headers = [(b"content-type", b"application/json")]

    status, response_headers, _ = _request(
        application,
        "/auth/session",
        method="POST",
        headers=headers,
        body=payload,
    )

    cookie = response_headers["set-cookie"]
    assert status == 200
    assert "cms_runner_session=" in cookie
    assert "runner-token-123456789" not in cookie
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=strict" in cookie

    session_cookie = cookie.split(";", 1)[0]
    api_status, _, _ = _request(
        application,
        "/api/modules",
        headers=[(b"cookie", session_cookie.encode("ascii"))],
    )
    assert api_status == 200


def test_invalid_session_token_is_rejected():
    application = create_app(_production_settings())
    payload = json.dumps({"token": "incorrect-token-0000"}).encode("utf-8")

    status, _, body = _request(
        application,
        "/auth/session",
        method="POST",
        headers=[(b"content-type", b"application/json")],
        body=payload,
    )

    assert status == 401
    assert json.loads(body) == {"detail": "Token no valido"}


def test_production_cors_is_closed_unless_explicitly_configured(monkeypatch):
    monkeypatch.delenv("CMS_RUNNER_CORS_ORIGINS", raising=False)

    assert _cors_origins(_production_settings()) == []

    monkeypatch.setenv("CMS_RUNNER_CORS_ORIGINS", "https://runner.example")
    assert _cors_origins(_production_settings()) == ["https://runner.example"]


def test_development_response_does_not_enable_hsts():
    application = create_app(
        RunnerSecuritySettings(environment="development", api_token="")
    )

    status, headers, _ = _request(application, "/health")

    assert status == 200
    assert "strict-transport-security" not in headers


def test_declared_oversized_request_is_rejected_before_reading_body():
    application = create_app(
        RunnerSecuritySettings(environment="development", api_token=""),
        max_request_body_bytes=4,
    )

    status, headers, body = _request(
        application,
        "/auth/session",
        method="POST",
        headers=[
            (b"content-type", b"application/json"),
            (b"content-length", b"5"),
        ],
        body=b"{}",
    )

    assert status == 413
    assert headers["cache-control"] == "no-store"
    assert json.loads(body) == {"detail": "La peticion supera el limite permitido"}


def test_streamed_oversized_request_is_stopped_without_content_length():
    application = create_app(
        RunnerSecuritySettings(environment="development", api_token=""),
        max_request_body_bytes=4,
    )

    status, _, body = _request(
        application,
        "/auth/session",
        method="POST",
        headers=[(b"content-type", b"application/json")],
        body=b"12345",
    )

    assert status == 413
    assert json.loads(body) == {"detail": "La peticion supera el limite permitido"}


def test_readiness_endpoint_returns_503_with_component_status(monkeypatch):
    monkeypatch.setattr(
        runner_app_module,
        "readiness_status",
        lambda: {
            "status": "not_ready",
            "checks": {"playwright_browser": False},
        },
    )
    application = create_app(_production_settings())

    status, headers, body = _request(application, "/health/ready")

    assert status == 503
    assert headers["cache-control"] == "no-store"
    assert json.loads(body)["detail"]["checks"]["playwright_browser"] is False


def test_readiness_endpoint_returns_200_when_all_checks_pass(monkeypatch):
    monkeypatch.setattr(
        runner_app_module,
        "readiness_status",
        lambda: {
            "status": "ready",
            "checks": {
                "frontend": True,
                "evidence_storage": True,
                "playwright_browser": True,
            },
        },
    )
    application = create_app(_production_settings())

    status, _, body = _request(application, "/health/ready")

    assert status == 200
    assert json.loads(body)["status"] == "ready"
