"""Cross-validation agent for de-duplication and ontology mapping."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from patient_profile.schemas.common import ExtractionField


@dataclass
class ValidationResult:
    fields: list[ExtractionField]
    issues: list[str]


class CrossValidationAgent:
    def __init__(self) -> None:
        pass

    def normalize_units(self, fields: Iterable[ExtractionField]) -> list[ExtractionField]:
        normalized = []
        for field in fields:
            if field.label.lower() == "blood pressure" and field.value:
                value = field.value.replace("mmHg", "").strip()
                field.normalized_value = f"{value} mmHg"
            normalized.append(field)
        return normalized

    def run(self, fields: list[ExtractionField]) -> ValidationResult:
        unique = {}
        issues: list[str] = []
        for field in fields:
            key = (field.label.lower(), field.normalized_value or field.value)
            if key in unique:
                existing = unique[key]
                if field.confidence.value > existing.confidence.value:
                    unique[key] = field
                else:
                    issues.append(f"Duplicate field suppressed: {field.label}")
                continue
            unique[key] = field
        normalized = self.normalize_units(unique.values())
        return ValidationResult(fields=list(normalized), issues=issues)
