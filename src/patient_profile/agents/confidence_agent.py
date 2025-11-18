"""Confidence scoring agent attaches provenance metadata."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from patient_profile.schemas.common import ConfidenceScore, ExtractionField


@dataclass
class ConfidenceResult:
    fields: list[ExtractionField]


class ConfidenceScoringAgent:
    def run(self, fields: Iterable[ExtractionField], document_id: int) -> ConfidenceResult:
        enriched: list[ExtractionField] = []
        for field in fields:
            confidence = field.confidence
            if confidence.source_document_id is None:
                confidence.source_document_id = document_id
            if confidence.highlight_region is None:
                confidence.highlight_region = {"type": "bbox", "value": [0, 0, 1, 1]}
            enriched.append(field)
        return ConfidenceResult(fields=enriched)
