"""Profile builder agent writes validated data to persistence layer."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from patient_profile.db import models
from patient_profile.db.session import get_session
from patient_profile.schemas.profile import ProfileSummary


@dataclass
class ProfileBuilderResult:
    profile: ProfileSummary


class ProfileBuilderAgent:
    def __init__(self, *, patient_id: int) -> None:
        self.patient_id = patient_id

    def run(self, profile: ProfileSummary) -> ProfileBuilderResult:
        with get_session() as session:
            patient = session.get(models.Patient, self.patient_id)
            if not patient:
                patient = models.Patient(id=self.patient_id)
                session.add(patient)
            patient.name = profile.demographics.name or patient.name
            patient.dob = profile.demographics.dob or patient.dob
            patient.sex = profile.demographics.gender or patient.sex
            patient.address = profile.demographics.address or patient.address
            patient.contact_info = {
                "phone": profile.demographics.phone,
                "email": profile.demographics.email,
            }
            patient.insurance_info = {
                "number": profile.demographics.insurance_number,
            }
        return ProfileBuilderResult(profile=profile)
