"""Document intake agent handles quality assessment and classification."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from fastapi import UploadFile

from patient_profile.schemas.document import DocumentType


@dataclass
class IntakeResult:
    document_type: DocumentType
    quality: dict
    enhanced_path: Path


class DocumentIntakeAgent:
    """Runs lightweight CV/OCR checks prior to extraction."""

    def __init__(self) -> None:
        self.accepted_mimetypes = {
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/heic",
        }

    def validate(self, uploaded_file: UploadFile) -> None:
        if uploaded_file.content_type not in self.accepted_mimetypes:
            raise ValueError(f"Unsupported file type: {uploaded_file.content_type}")

    def enhance(self, path: Path) -> Path:
        image = cv2.imread(str(path))
        if image is None:
            return path
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        enhanced = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 5
        )
        enhanced_path = path.with_name(path.stem + "_enhanced" + path.suffix)
        cv2.imwrite(str(enhanced_path), enhanced)
        return enhanced_path

    def classify(self, text_hint: str) -> DocumentType:
        hint = text_hint.lower()
        if "discharge" in hint:
            return "discharge_summary"
        if "prescription" in hint or "rx" in hint:
            return "prescription"
        if "lab" in hint or "hematology" in hint:
            return "lab_report"
        if "progress note" in hint or "note" in hint:
            return "progress_note"
        if "insurance" in hint:
            return "insurance_card"
        if "immunization" in hint:
            return "immunization_record"
        if "wearable" in hint:
            return "wearables_report"
        return "unknown"

    def run(self, path: Path, *, extracted_text_hint: str = "") -> IntakeResult:
        enhanced_path = self.enhance(path)
        quality_metrics = self._estimate_quality(enhanced_path)
        doc_type = self.classify(extracted_text_hint or path.name)
        return IntakeResult(document_type=doc_type, quality=quality_metrics, enhanced_path=enhanced_path)

    def _estimate_quality(self, path: Path) -> dict:
        image = cv2.imread(str(path))
        if image is None:
            return {
                "resolution": None,
                "blur_score": None,
                "rotation": 0,
                "needs_rotation": False,
            }
        resolution = {"w": image.shape[1], "h": image.shape[0]}
        blur_score = cv2.Laplacian(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        rotation = 0  # placeholder for rotation detection
        return {
            "resolution": resolution,
            "blur_score": float(blur_score),
            "rotation": rotation,
            "needs_rotation": rotation not in (0, 180),
        }
