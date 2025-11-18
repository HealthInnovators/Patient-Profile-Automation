"""Profile read endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from patient_profile.db.models import Patient
from patient_profile.db.session import get_session
from patient_profile.schemas.common import ConfidenceScore
from patient_profile.schemas.profile import Demographics, ProfileSummary

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/{patient_id}/profile", response_model=ProfileSummary)
def get_profile(patient_id: int) -> ProfileSummary:
    with get_session() as session:
        patient = session.get(Patient, patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        contact_info = patient.contact_info or {}
        return ProfileSummary(
            patient_id=patient.id,
            demographics=Demographics(
                name=patient.name,
                gender=patient.sex,
                dob=patient.dob,
                address=patient.address,
                phone=contact_info.get("phone"),
                email=contact_info.get("email"),
                insurance_number=(patient.insurance_info or {}).get("number"),
                id_numbers=[],
                confidence=ConfidenceScore(value=0.5),
            ),
            medical_history=[],
            surgeries=[],
            allergies=[],
            immunizations=[],
            treatments=[],
            family_history=[],
            medications=[],
            lab_results=[],
            vitals=[],
            lifestyle=[],
            clinical_summary="Pending AI extraction",
            risk_score=None,
            timeline=[],
            pending_verification=[],
            generated_at=patient.created_at,
        )
