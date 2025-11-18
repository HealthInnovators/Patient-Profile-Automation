"""RabbitMQ publisher for pipeline jobs."""
from __future__ import annotations

import asyncio
import json
from typing import Any, Optional

import aio_pika

from patient_profile.config import settings


class PipelineTaskPublisher:
    def __init__(self, *, queue_name: Optional[str] = None) -> None:
        self.queue_name = queue_name or settings.rabbitmq_queue
        self._connection: aio_pika.RobustConnection | None = None
        self._lock = asyncio.Lock()

    async def _get_connection(self) -> aio_pika.RobustConnection:
        if self._connection and not self._connection.is_closed:
            return self._connection
        async with self._lock:
            if self._connection and not self._connection.is_closed:
                return self._connection
            self._connection = await aio_pika.connect_robust(settings.rabbitmq_url)
            return self._connection

    async def publish(self, message: dict[str, Any]) -> None:
        connection = await self._get_connection()
        channel = await connection.channel()
        queue = await channel.declare_queue(self.queue_name, durable=True)
        payload = json.dumps(message, default=str).encode("utf-8")
        await channel.default_exchange.publish(
            aio_pika.Message(
                body=payload,
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=queue.name,
        )

    async def close(self) -> None:
        if self._connection and not self._connection.is_closed:
            await self._connection.close()
            self._connection = None
