"""High-level orchestration of the multi-agent workflow."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from patient_profile.agents.confidence_agent import ConfidenceScoringAgent
from patient_profile.agents.document_intake import DocumentIntakeAgent
from patient_profile.agents.extraction_agent import MedicalNlpExtractionAgent
from patient_profile.agents.ocr_agent import OcrExtractionAgent
from patient_profile.agents.profile_builder import ProfileBuilderAgent
from patient_profile.agents.validation_agent import CrossValidationAgent
from patient_profile.config import settings
from patient_profile.schemas.common import AgentStatus, ConfidenceScore, ExtractionField
from patient_profile.schemas.profile import Demographics, ProfileSummary
from patient_profile.services.status_stream import StatusPublisher


@dataclass
class PipelineResult:
    profile_summary: ProfileSummary
    agent_statuses: list[AgentStatus]


class PatientProfilePipeline:
    def __init__(self, *, status_publisher: StatusPublisher | None = None) -> None:
        self.document_intake = DocumentIntakeAgent()
        self.ocr_agent = OcrExtractionAgent(layout_model=settings.layout_model)
        self.extraction_agent = MedicalNlpExtractionAgent(model_name=settings.medgemma_model)
        self.validation_agent = CrossValidationAgent()
        self.confidence_agent = ConfidenceScoringAgent()
        self.status_publisher = status_publisher
        self.document_id: int | None = None

    def run(
        self,
        *,
        patient_id: int,
        document_path: Path,
        document_id: int | None = None,
    ) -> PipelineResult:
        self.document_id = document_id
        statuses: list[AgentStatus] = []

        def track(name: str, fn):
            started = datetime.utcnow()
            running = AgentStatus(
                name=name,
                started_at=started,
                finished_at=None,
                status="running",
                error_message=None,
            )
            self._emit_status(running, statuses)
            try:
                result = fn()
            except Exception as exc:  # noqa: BLE001
                failed = AgentStatus(
                    name=name,
                    started_at=started,
                    finished_at=datetime.utcnow(),
                    status="failed",
                    error_message=str(exc),
                )
                self._emit_status(failed, statuses)
                raise
            completed = AgentStatus(
                name=name,
                started_at=started,
                finished_at=datetime.utcnow(),
                status="completed",
                error_message=None,
            )
            self._emit_status(completed, statuses)
            return result

        intake = track("document_intake", lambda: self.document_intake.run(document_path))
        ocr = track("ocr_extraction", lambda: self.ocr_agent.run(intake.enhanced_path))
        extraction = track("clinical_extraction", lambda: self.extraction_agent.run(ocr.text))

        fields = self._convert_to_fields(extraction)
        validated = track("cross_validation", lambda: self.validation_agent.run(fields))
        confidence = track(
            "confidence_scoring",
            lambda: self.confidence_agent.run(
                validated.fields, document_id=document_id or self.document_id or 0
            ),
        )

        profile = self._build_profile(
            patient_id=patient_id,
            data=extraction,
            fields=confidence.fields,
        )
        builder_agent = ProfileBuilderAgent(patient_id=patient_id)
        track("profile_builder", lambda: builder_agent.run(profile))
        return PipelineResult(profile_summary=profile, agent_statuses=statuses)

    def _emit_status(self, status: AgentStatus, sink: list[AgentStatus]) -> None:
        sink.append(status)
        if self.status_publisher and self.document_id is not None:
            self.status_publisher.publish(self.document_id, status)

    def _convert_to_fields(self, extraction) -> list[ExtractionField]:
        fields: list[ExtractionField] = []
        for entry in extraction.medical_history:
            fields.append(
                ExtractionField(
                    label=entry.get("label", "condition"),
                    value=entry.get("value"),
                    normalized_value=entry.get("normalized"),
                    ontology_code=entry.get("code"),
                    ontology_system="ICD10",
                    confidence=ConfidenceScore(value=entry.get("confidence", 0.6)),
                    needs_review=entry.get("confidence", 0.6) < 0.8,
                )
            )
        return fields

    def _build_profile(self, *, patient_id: int, data, fields: Iterable[ExtractionField]) -> ProfileSummary:
        now = datetime.utcnow()
        demographics = data.demographics or {}
        profile = ProfileSummary(
            patient_id=patient_id,
            demographics=Demographics(
                name=demographics.get("name"),
                gender=demographics.get("gender"),
                dob=demographics.get("dob"),
                address=demographics.get("address"),
                phone=demographics.get("phone"),
                email=demographics.get("email"),
                insurance_number=demographics.get("insurance_number"),
                id_numbers=demographics.get("id_numbers", []),
                confidence=ConfidenceScore(value=demographics.get("confidence", {}).get("value", 0.4)),
            ),
            medical_history=list(fields),
            surgeries=[],
            allergies=[],
            immunizations=[],
            treatments=[],
            family_history=[],
            medications=[],
            lab_results=[],
            vitals=[],
            lifestyle=[],
            clinical_summary="To be generated",
            risk_score=None,
            timeline=[],
            pending_verification=[field for field in fields if field.needs_review],
            generated_at=now,
        )
        return profile
