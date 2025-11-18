"""Upload endpoints hooking into the multi-agent pipeline."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from starlette.responses import StreamingResponse

from patient_profile.config import settings
from patient_profile.db import models
from patient_profile.db.session import get_session
from patient_profile.queue.publisher import PipelineTaskPublisher
from patient_profile.schemas.common import AgentStatus
from patient_profile.schemas.document import StatusEvent, UploadResponse, UploadedDocument
from patient_profile.services.pipeline import PatientProfilePipeline
from patient_profile.services.speech import SpeechToTextService
from patient_profile.services.status_stream import StatusPublisher, StatusStream
from patient_profile.services.voice_pipeline import VoiceNotePipeline
from patient_profile.utils.files import compute_sha256_from_file, persist_upload, sha256sum

router = APIRouter(prefix="/documents", tags=["documents"])
status_stream = StatusStream()


def get_pipeline() -> PatientProfilePipeline:
    return PatientProfilePipeline(status_publisher=StatusPublisher())


def get_voice_pipeline() -> VoiceNotePipeline:
    return VoiceNotePipeline(status_publisher=StatusPublisher())


def get_task_publisher() -> PipelineTaskPublisher:
    return PipelineTaskPublisher()


def get_speech_service() -> SpeechToTextService:
    return SpeechToTextService()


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
        "job_type": "document",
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


@router.post("/voice-note", response_model=UploadResponse)
async def submit_voice_note(
    patient_id: int = Form(...),
    transcript: str | None = Form(None),
    audio: UploadFile | None = File(None),
    background: BackgroundTasks | None = None,
    pipeline: VoiceNotePipeline = Depends(get_voice_pipeline),
    task_publisher: PipelineTaskPublisher = Depends(get_task_publisher),
    speech_service: SpeechToTextService = Depends(get_speech_service),
) -> UploadResponse:
    if not transcript and not audio:
        raise HTTPException(status_code=400, detail="Provide either transcript text or audio input.")

    stored_path: Path | None = None
    sha256: str | None = None
    if audio:
        stored_path = persist_upload(audio, destination=settings.voice_upload_dir / audio.filename)
        sha256 = compute_sha256_from_file(stored_path)
    transcript = speech_service.transcribe(stored_path, fallback=transcript)
    if not transcript:
        raise HTTPException(status_code=422, detail="Unable to derive transcript from input.")

    media_type = "audio" if audio else "text"
    mime_type = audio.content_type if audio else "text/plain"
    size_bytes = stored_path.stat().st_size if stored_path else len(transcript.encode("utf-8"))
    if not sha256:
        sha256 = sha256sum(transcript.encode("utf-8"))

    with get_session() as session:
        document = models.Document(
            patient_id=patient_id,
            document_type="voice_note",
            media_type=media_type,
            status="queued" if settings.queue_backend == "rabbitmq" else "processing",
            file_path=str(stored_path) if stored_path else None,
            file_sha256=sha256,
            transcript=transcript,
            meta={"mime_type": mime_type, "source": "voice_note"},
        )
        session.add(document)
        session.flush()
        document_id = document.id

    intake_status = AgentStatus(
        name="voice_note_ingest",
        started_at=datetime.utcnow(),
        finished_at=datetime.utcnow(),
        status="completed",
        error_message=None,
    )

    document_payload = UploadedDocument(
        doc_id=document_id,
        patient_id=patient_id,
        document_type="voice_note",
        media_type=media_type,
        status="queued" if settings.queue_backend == "rabbitmq" else "processing",
        original_filename=audio.filename if audio else "voice-note",
        stored_path=stored_path,
        size_bytes=size_bytes,
        mime_type=mime_type,
        sha256=sha256,
        created_at=datetime.utcnow(),
        quality={"source": "voice_note"},
        ingestion_agent_status=intake_status,
        status_stream_url=f"{settings.api_prefix}/documents/{document_id}/stream",
        transcript=transcript,
    )

    job_payload = {
        "patient_id": patient_id,
        "document_id": document_id,
        "transcript": transcript,
        "job_type": "voice_note",
    }

    if settings.queue_backend == "rabbitmq":
        await task_publisher.publish(job_payload)
    else:
        def run_voice_pipeline() -> None:
            pipeline.run(patient_id=patient_id, document_id=document_id, transcript=transcript)
            _update_document_status(document_id, "processed")

        if background is not None and settings.enable_background_workers:
            background.add_task(run_voice_pipeline)
        else:
            run_voice_pipeline()

    return UploadResponse(message="Voice note received", document=document_payload)


@router.get("/{document_id}/stream", response_model=None)
async def stream_status(document_id: int) -> StreamingResponse:
    async def event_generator():
        async for payload in status_stream.stream(document_id):
            yield f"data: {json.dumps(StatusEvent(**payload).model_dump())}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
