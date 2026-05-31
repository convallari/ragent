from datetime import datetime, timezone
import hmac

from fastapi import APIRouter, Depends, HTTPException, Response, Request

from backend.config.settings import get_settings
from backend.domain.models.auth import LoginRequest, LoginResponse, RefreshResponse
from backend.infrastructure.auth.jwt_service import JWTService

router = APIRouter(tags=["auth"])


def get_jwt_service() -> JWTService:
    return JWTService(get_settings())


def _set_refresh_cookie(response: Response, token: str, expires_at: datetime) -> None:
    response.set_cookie(
        key="refresh_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="strict",
        expires=int(expires_at.timestamp()),
        path="/api/v1/auth/refresh",
    )


@router.post("/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest, response: Response, service: JWTService = Depends(get_jwt_service)):
    settings = get_settings()
    if not settings.auth_admin_password:
        raise HTTPException(status_code=500, detail="Auth password is not configured")

    if request.username != settings.auth_admin_user or not hmac.compare_digest(
        request.password, settings.auth_admin_password
    ):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    tokens = service.issue_tokens(request.username)
    _set_refresh_cookie(response, tokens.refresh_token, tokens.refresh_expires_at)
    expires_in = int(tokens.access_expires_at.replace(tzinfo=timezone.utc).timestamp() - datetime.now(timezone.utc).timestamp())
    return LoginResponse(access_token=tokens.access_token, expires_in=max(1, expires_in))


@router.post("/auth/refresh", response_model=RefreshResponse)
async def refresh_token(request: Request, response: Response, service: JWTService = Depends(get_jwt_service)):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Missing refresh token")

    payload = service.verify_refresh_token(refresh_token)
    subject = str(payload.get("sub") or "")
    if not subject:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    tokens = service.issue_tokens(subject)
    _set_refresh_cookie(response, tokens.refresh_token, tokens.refresh_expires_at)
    expires_in = int(tokens.access_expires_at.replace(tzinfo=timezone.utc).timestamp() - datetime.now(timezone.utc).timestamp())
    return RefreshResponse(access_token=tokens.access_token, expires_in=max(1, expires_in))


@router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="refresh_token", path="/api/v1/auth/refresh")
    return {"status": "ok"}
