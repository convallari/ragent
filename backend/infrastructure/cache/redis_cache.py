from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis


class RedisCache:
    def __init__(self, client: redis.Redis, namespace: str = "rag") -> None:
        self.client = client
        self.namespace = namespace

    def _key(self, key: str) -> str:
        return f"{self.namespace}:{key}"

    async def get_json(self, key: str) -> Any | None:
        value = await self.client.get(self._key(key))
        if value is None:
            return None
        return json.loads(value)

    async def set_json(self, key: str, value: Any, ttl_seconds: int) -> None:
        payload = json.dumps(value, ensure_ascii=False)
        await self.client.set(self._key(key), payload, ex=ttl_seconds)
