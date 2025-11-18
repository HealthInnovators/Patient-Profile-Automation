"""Upload endpoints hooking into the multi-agent pipeline."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from starlette.responses import StreamingResponse

from patient_profile.config import settings
from patient_profile.db import models
from patient_profile.db.session import get_session
from patient_profile.queue.publisher import PipelineTaskPublisher
from patient_profile.schemas.common import AgentStatus
from patient_profile.schemas.document import StatusEvent, UploadResponse, UploadedDocument
from patient_profile.services.pipeline import PatientProfilePipeline
from patient_profile.services.status_stream import StatusPublisher, StatusStream
from patient_profile.utils.files import compute_sha256_from_file, persist_upload

router = APIRouter(prefix="/documents", tags=["documents"])
status_stream = StatusStream()


def get_pipeline() -> PatientProfilePipeline:
    return PatientProfilePipeline(status_publisher=StatusPublisher())


def get_task_publisher() -> PipelineTaskPublisher:
    return PipelineTaskPublisher()


def _update_document_status(doc_id: int, status: str) -> None:
    with get_session() as session:
        document = session.get(models.Document, doc_id)
        if document:
            document.status = status


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    patient_id: int,
    file: UploadFile = File(...),
    background: BackgroundTasks | None = None,
    pipeline: PatientProfilePipeline = Depends(get_pipeline),
    task_publisher: PipelineTaskPublisher = Depends(get_task_publisher),
) -> UploadResponse:
    stored_path = persist_upload(file, destination=settings.upload_dir / file.filename)
    sha256 = compute_sha256_from_file(stored_path)
    document_id: int
    with get_session() as session:
        document = models.Document(
            patient_id=patient_id,
            document_type="unknown",
            status="queued" if settings.queue_backend == "rabbitmq" else "processing",
            file_path=str(stored_path),
            file_sha256=sha256,
            meta={"mime_type": file.content_type or "application/octet-stream"},
        )
        session.add(document)
        session.flush()
        document_id = document.id

    intake_status = AgentStatus(
        name="upload",
        started_at=datetime.utcnow(),
        finished_at=datetime.utcnow(),
        status="completed",
        error_message=None,
    )

    document_payload = UploadedDocument(
        doc_id=document_id,
        patient_id=patient_id,
        document_type="unknown",
        status="queued" if settings.queue_backend == "rabbitmq" else "processing",
        original_filename=file.filename,
        stored_path=stored_path,
        size_bytes=stored_path.stat().st_size,
        mime_type=file.content_type or "application/octet-stream",
        sha256=sha256,
        created_at=datetime.utcnow(),
        quality={},
        ingestion_agent_status=intake_status,
        status_stream_url=f"{settings.api_prefix}/documents/{document_id}/stream",
    )

    job_payload = {
        "patient_id": patient_id,
        "document_id": document_id,
        "path": str(stored_path),
    }

    if settings.queue_backend == "rabbitmq":
        await task_publisher.publish(job_payload)
    else:
        def run_pipeline(path: Path) -> None:
            pipeline.run(patient_id=patient_id, document_path=path, document_id=document_id)
            _update_document_status(document_id, "processed")

        if background is not None and settings.enable_background_workers:
            background.add_task(run_pipeline, stored_path)
        else:
            run_pipeline(stored_path)

    return UploadResponse(message="Upload received", document=document_payload)


@router.get("/{document_id}/stream", response_model=None)
async def stream_status(document_id: int) -> StreamingResponse:
    async def event_generator():
        async for payload in status_stream.stream(document_id):
            yield f"data: {json.dumps(StatusEvent(**payload).model_dump())}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
