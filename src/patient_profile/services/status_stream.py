"""Utilities for publishing and streaming agent status updates."""
from __future__ import annotations

import json
from typing import AsyncIterator, Optional

import redis
from redis import asyncio as aioredis

from patient_profile.config import settings
from patient_profile.schemas.common import AgentStatus


def _channel(document_id: int) -> str:
    return f"{settings.status_channel_prefix}:{document_id}"


def _history_key(document_id: int) -> str:
    return f"{settings.status_channel_prefix}:history:{document_id}"


class StatusPublisher:
    """Publishes agent status updates via Redis Pub/Sub and stores short history."""

    def __init__(self, client: Optional[redis.Redis] = None) -> None:
        self._client = client or redis.Redis.from_url(settings.redis_url, decode_responses=True)

    def publish(self, document_id: int, status: AgentStatus) -> None:
        payload = {"document_id": document_id, "agent_status": status.model_dump(mode="json")}
        serialized = json.dumps(payload, default=str)
        channel = _channel(document_id)
        history_key = _history_key(document_id)
        self._client.publish(channel, serialized)
        self._client.lpush(history_key, serialized)
        self._client.ltrim(history_key, 0, 49)


class StatusStream:
    """Async helper that yields historic + live status events for SSE consumers."""

    def __init__(self) -> None:
        self._client = aioredis.from_url(settings.redis_url, decode_responses=True)

    async def stream(self, document_id: int) -> AsyncIterator[dict]:
        history_key = _history_key(document_id)
        historical = await self._client.lrange(history_key, 0, -1)
        for entry in reversed(historical):
            yield json.loads(entry)

        pubsub = self._client.pubsub()
        await pubsub.subscribe(_channel(document_id))
        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                data = message.get("data")
                if not data:
                    continue
                yield json.loads(data)
        finally:
            await pubsub.unsubscribe(_channel(document_id))
            await pubsub.close()
