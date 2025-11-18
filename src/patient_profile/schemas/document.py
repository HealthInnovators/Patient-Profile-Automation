"""Schemas describing document ingestion."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, HttpUrl

from patient_profile.schemas.common import AgentStatus


DocumentType = Literal[
    "prescription",
    "lab_report",
    "imaging_report",
    "insurance_card",
    "progress_note",
    "referral_summary",
    "discharge_summary",
    "immunization_record",
    "wearables_report",
    "unknown",
]


class UploadedDocument(BaseModel):
    doc_id: Optional[int]
    patient_id: Optional[int]
    document_type: DocumentType = "unknown"
    status: str = "received"
    original_filename: str
    stored_path: Path
    size_bytes: int
    mime_type: str
    sha256: str
    created_at: datetime
    quality: dict
    ingestion_agent_status: AgentStatus
    status_stream_url: Optional[str]


class DocumentStatus(BaseModel):
    document: UploadedDocument
    agents: list[AgentStatus]


class UploadResponse(BaseModel):
    message: str
    document: UploadedDocument


class DocumentPreview(BaseModel):
    document_id: int
    thumbnail_url: Optional[HttpUrl]
    extraction_summary: dict
    confidence_bucket: str


class StatusEvent(BaseModel):
    document_id: int
    agent_status: AgentStatus
