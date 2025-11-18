"""Shared Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ConfidenceScore(BaseModel):
    value: float = Field(ge=0.0, le=1.0)
    source_document_id: Optional[int] = None
    source_field: Optional[str] = None
    highlight_region: Optional[dict] = Field(
        default=None,
        description="Bounding box or polygon coordinates used to visually highlight the origin.",
    )


class TimelineEvent(BaseModel):
    label: str
    timestamp: datetime
    description: Optional[str]
    document_id: Optional[int]
    confidence: Optional[float]


class ExtractionField(BaseModel):
    label: str
    value: Optional[str]
    normalized_value: Optional[str]
    ontology_code: Optional[str]
    ontology_system: Optional[Literal["SNOMED", "ICD10", "ATC"]]
    confidence: ConfidenceScore
    needs_review: bool = False


class AgentStatus(BaseModel):
    name: str
    started_at: datetime
    finished_at: Optional[datetime]
    status: Literal["pending", "running", "completed", "failed"]
    error_message: Optional[str]
