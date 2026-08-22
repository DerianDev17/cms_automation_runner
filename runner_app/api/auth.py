"""Sesion web basada en el token configurado para el runner."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from ..security import (
    SESSION_COOKIE_NAME,
    RunnerSecuritySettings,
    create_session_token,
)


router = APIRouter(prefix="/auth", tags=["auth"])


class SessionRequest(BaseModel):
    token: str = Field(max_length=4_096)


def _settings(request: Request) -> RunnerSecuritySettings:
    return request.app.state.security_settings


@router.post("/session")
def create_session(
    body: SessionRequest,
    request: Request,
    response: Response,
) -> dict[str, bool]:
    settings = _settings(request)
    if not settings.is_auth_required:
        return {"authenticated": True, "auth_required": False}
    if not secrets.compare_digest(body.token, settings.api_token):
        raise HTTPException(status_code=401, detail="Token no valido")

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=create_session_token(settings),
        max_age=settings.session_seconds,
        httponly=True,
        secure=settings.is_production,
        samesite="strict",
        path="/",
    )
    return {"authenticated": True, "auth_required": True}


@router.delete("/session")
def delete_session(response: Response) -> dict[str, bool]:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return {"authenticated": False}
