"""Politicas de acceso y cabeceras seguras para el runner web."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from dataclasses import dataclass

from fastapi import Request
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


SESSION_COOKIE_NAME = "cms_runner_session"
MINIMUM_TOKEN_LENGTH = 16
PRODUCTION_ENVIRONMENTS = {"prod", "production"}
PROTECTED_PATHS = {"/docs", "/redoc", "/openapi.json"}


@dataclass(frozen=True)
class RunnerSecuritySettings:
    environment: str
    api_token: str
    session_seconds: int = 28_800

    @property
    def is_production(self) -> bool:
        return self.environment in PRODUCTION_ENVIRONMENTS

    @property
    def is_auth_required(self) -> bool:
        return bool(self.api_token)

    @classmethod
    def from_environment(cls) -> "RunnerSecuritySettings":
        environment = os.getenv("CMS_RUNNER_ENV", "development").strip().lower()
        token = os.getenv("CMS_RUNNER_API_TOKEN", "").strip()
        raw_session_seconds = os.getenv("CMS_RUNNER_SESSION_SECONDS", "28800")
        try:
            session_seconds = int(raw_session_seconds)
        except ValueError as exc:
            raise RuntimeError(
                "CMS_RUNNER_SESSION_SECONDS debe ser un numero entero"
            ) from exc
        settings = cls(
            environment=environment,
            api_token=token,
            session_seconds=session_seconds,
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if self.is_production and not self.api_token:
            raise RuntimeError(
                "CMS_RUNNER_API_TOKEN es obligatorio en modo production"
            )
        if self.api_token and len(self.api_token) < MINIMUM_TOKEN_LENGTH:
            raise RuntimeError(
                f"CMS_RUNNER_API_TOKEN debe tener al menos {MINIMUM_TOKEN_LENGTH} caracteres"
            )
        if not 300 <= self.session_seconds <= 86_400:
            raise RuntimeError(
                "CMS_RUNNER_SESSION_SECONDS debe estar entre 300 y 86400"
            )


def has_valid_runner_token(
    request: Request,
    settings: RunnerSecuritySettings,
) -> bool:
    if not settings.is_auth_required:
        return True

    authorization = request.headers.get("authorization", "")
    scheme, _, bearer_token = authorization.partition(" ")
    if scheme.lower() == "bearer" and bearer_token:
        return secrets.compare_digest(bearer_token.strip(), settings.api_token)
    return is_valid_session_token(
        request.cookies.get(SESSION_COOKIE_NAME, ""),
        settings,
    )


def create_session_token(settings: RunnerSecuritySettings) -> str:
    expires_at = int(time.time()) + settings.session_seconds
    nonce = secrets.token_urlsafe(12)
    payload = f"{expires_at}.{nonce}"
    signature = hmac.new(
        settings.api_token.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}.{signature}"


def is_valid_session_token(
    session_token: str,
    settings: RunnerSecuritySettings,
) -> bool:
    if not session_token:
        return False
    try:
        raw_expiration, nonce, supplied_signature = session_token.split(".", 2)
        expires_at = int(raw_expiration)
    except (TypeError, ValueError):
        return False
    if expires_at < int(time.time()) or not nonce or not supplied_signature:
        return False

    payload = f"{raw_expiration}.{nonce}"
    expected_signature = hmac.new(
        settings.api_token.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return secrets.compare_digest(supplied_signature, expected_signature)


def is_public_network_allowed() -> bool:
    return bool(os.getenv("CMS_RUNNER_API_TOKEN", "").strip())


def _is_protected_path(path: str) -> bool:
    return path == "/api" or path.startswith("/api/") or path in PROTECTED_PATHS


class RunnerSecurityMiddleware:
    def __init__(self, app: ASGIApp, settings: RunnerSecuritySettings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("method") == "OPTIONS":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if not self.settings.is_auth_required or not _is_protected_path(path):
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        if has_valid_runner_token(request, self.settings):
            await self.app(scope, receive, send)
            return

        response = JSONResponse(
            status_code=401,
            content={"detail": "Autenticacion requerida"},
            headers={"WWW-Authenticate": "Bearer"},
        )
        await response(scope, receive, send)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, *, enable_hsts: bool = False) -> None:
        self.app = app
        self.enable_hsts = enable_hsts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_with_security_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["X-XSS-Protection"] = "0"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Cross-Origin-Opener-Policy"] = "same-origin"
                headers["Permissions-Policy"] = (
                    "camera=(), microphone=(), geolocation=()"
                )
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; base-uri 'none'; form-action 'self'; "
                    "frame-ancestors 'none'; object-src 'none'; script-src 'self'; "
                    "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                    "media-src 'self'; connect-src 'self'"
                )
                path = scope.get("path", "")
                if (
                    path == "/api"
                    or path == "/health/ready"
                    or path.startswith(("/api/", "/auth/"))
                ):
                    headers["Cache-Control"] = "no-store"
                if self.enable_hsts:
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        await self.app(scope, receive, send_with_security_headers)
