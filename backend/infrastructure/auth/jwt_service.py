from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt

from backend.config.settings import Settings


@dataclass(slots=True)
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime


class JWTService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._private_key = self._load_key(settings.jwt_private_key_path)
        self._public_key = self._load_key(settings.jwt_public_key_path)

    def issue_tokens(self, subject: str) -> TokenPair:
        now = datetime.now(timezone.utc)
        access_expires = now + timedelta(minutes=self.settings.access_token_expire_minutes)
        refresh_expires = now + timedelta(days=self.settings.refresh_token_expire_days)

        access_token = self._encode_token(
            {
                "sub": subject,
                "iss": self.settings.jwt_issuer,
                "aud": self.settings.jwt_audience,
                "type": "access",
                "iat": int(now.timestamp()),
                "exp": int(access_expires.timestamp()),
            }
        )
        refresh_token = self._encode_token(
            {
                "sub": subject,
                "iss": self.settings.jwt_issuer,
                "aud": self.settings.jwt_audience,
                "type": "refresh",
                "iat": int(now.timestamp()),
                "exp": int(refresh_expires.timestamp()),
            }
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=access_expires,
            refresh_expires_at=refresh_expires,
        )

    def verify_access_token(self, token: str) -> dict[str, Any]:
        payload = self._decode_token(token)
        if payload.get("type") != "access":
            raise jwt.InvalidTokenError("Invalid token type")
        return payload

    def verify_refresh_token(self, token: str) -> dict[str, Any]:
        payload = self._decode_token(token)
        if payload.get("type") != "refresh":
            raise jwt.InvalidTokenError("Invalid token type")
        return payload

    def _encode_token(self, payload: dict[str, Any]) -> str:
        return jwt.encode(payload, self._private_key, algorithm=self.settings.jwt_algorithm)

    def _decode_token(self, token: str) -> dict[str, Any]:
        return jwt.decode(
            token,
            self._public_key,
            algorithms=[self.settings.jwt_algorithm],
            issuer=self.settings.jwt_issuer,
            audience=self.settings.jwt_audience,
        )

    def _load_key(self, key_path: str) -> str:
        path = Path(key_path)
        if not path.exists():
            raise FileNotFoundError(f"JWT key not found: {path}")
        return path.read_text(encoding="utf-8")
