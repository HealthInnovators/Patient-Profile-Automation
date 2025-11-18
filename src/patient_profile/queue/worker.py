"""RabbitMQ worker that executes the patient profile pipeline."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import aio_pika

from patient_profile.config import settings
from patient_profile.services.pipeline import PatientProfilePipeline
from patient_profile.services.status_stream import StatusPublisher


async def _process_payload(payload: dict[str, Any]) -> None:
    patient_id = payload["patient_id"]
    document_id = payload["document_id"]
    document_path = Path(payload["path"])

    publisher = StatusPublisher()
    pipeline = PatientProfilePipeline(status_publisher=publisher)
    pipeline.run(
        patient_id=patient_id,
        document_path=document_path,
        document_id=document_id,
    )


async def handle_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process():
        payload = json.loads(message.body)
        await _process_payload(payload)


async def main() -> None:
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=1)
    queue = await channel.declare_queue(settings.rabbitmq_queue, durable=True)
    await queue.consume(handle_message)
    print(f" [*] Worker listening on {settings.rabbitmq_queue}. Press Ctrl+C to exit.")
    try:
        await asyncio.Future()
    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
