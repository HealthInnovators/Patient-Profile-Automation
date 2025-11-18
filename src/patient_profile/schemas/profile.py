"""Structured patient profile schema."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from patient_profile.schemas.common import ConfidenceScore, ExtractionField, TimelineEvent


class Demographics(BaseModel):
    name: Optional[str]
    gender: Optional[str]
    dob: Optional[date]
    address: Optional[str]
    phone: Optional[str]
    email: Optional[EmailStr]
    insurance_number: Optional[str]
    id_numbers: list[str] = Field(default_factory=list)
    confidence: ConfidenceScore


class Allergy(BaseModel):
    substance: str
    reaction: Optional[str]
    severity: Optional[str]
    confidence: ConfidenceScore


class MedicationEntry(BaseModel):
    drug_name: str
    dose: Optional[str]
    frequency: Optional[str]
    duration: Optional[str]
    atc_code: Optional[str]
    confidence: ConfidenceScore


class LabResultEntry(BaseModel):
    parameter: str
    value: str
    units: Optional[str]
    reference_range: Optional[str]
    abnormal_flag: Optional[bool]
    confidence: ConfidenceScore


class VitalEntry(BaseModel):
    label: str
    value: str
    units: Optional[str]
    confidence: ConfidenceScore


class LifestyleEntry(BaseModel):
    category: str
    value: str
    confidence: ConfidenceScore


class ProfileSummary(BaseModel):
    patient_id: int
    demographics: Demographics
    medical_history: list[ExtractionField]
    surgeries: list[ExtractionField]
    allergies: list[Allergy]
    immunizations: list[ExtractionField]
    treatments: list[ExtractionField]
    family_history: list[ExtractionField]
    medications: list[MedicationEntry]
    lab_results: list[LabResultEntry]
    vitals: list[VitalEntry]
    lifestyle: list[LifestyleEntry]
    clinical_summary: str
    risk_score: Optional[float]
    timeline: list[TimelineEvent]
    pending_verification: list[ExtractionField]
    generated_at: datetime
