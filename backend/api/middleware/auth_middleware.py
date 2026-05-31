from __future__ import annotations

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from backend.config.settings import get_settings
from backend.infrastructure.auth.jwt_service import JWTService


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.settings = get_settings()
        self.jwt_service = JWTService(self.settings)
        self.exempt_paths = {
            "/health",
            "/metrics",
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
            "/api/v1/auth/logout",
        }

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in self.exempt_paths:
            return await call_next(request)

        auth_header = request.headers.get("authorization") or ""
        if not auth_header.lower().startswith("bearer "):
            return JSONResponse({"detail": "Missing bearer token"}, status_code=401)
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = self.jwt_service.verify_access_token(token)
        except Exception as exc:
            return JSONResponse({"detail": f"Invalid token: {exc}"}, status_code=401)

        request.state.user = payload
        return await call_next(request)
