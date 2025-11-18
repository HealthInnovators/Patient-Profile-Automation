"""Database models describing the structured patient profile tables."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    dob: Mapped[Optional[Date]]
    sex: Mapped[Optional[str]] = mapped_column(String(32))
    contact_info: Mapped[Optional[dict]] = mapped_column(JSON)
    address: Mapped[Optional[str]] = mapped_column(Text)
    insurance_info: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    documents: Mapped[list[Document]] = relationship(back_populates="patient")
    medical_history: Mapped[list[MedicalHistory]] = relationship(back_populates="patient")
    medications: Mapped[list[Medication]] = relationship(back_populates="patient")
    lab_results: Mapped[list[LabResult]] = relationship(back_populates="patient")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    document_type: Mapped[Optional[str]] = mapped_column(String(64))
    media_type: Mapped[str] = mapped_column(String(32), default="document")
    status: Mapped[str] = mapped_column(String(32), default="received")
    file_path: Mapped[Optional[str]] = mapped_column(String(512))
    file_sha256: Mapped[str] = mapped_column(String(64), index=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    extraction_json: Mapped[dict] = mapped_column(JSON, default=dict)
    transcript: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    patient: Mapped[Patient] = relationship(back_populates="documents")


class MedicalHistory(Base):
    __tablename__ = "medical_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    condition_name: Mapped[str] = mapped_column(String(255))
    onset_date: Mapped[Optional[Date]]
    icd10_code: Mapped[Optional[str]] = mapped_column(String(16))
    confidence_score: Mapped[Optional[float]] = mapped_column(Numeric(4, 3))

    patient: Mapped[Patient] = relationship(back_populates="medical_history")


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    drug: Mapped[str] = mapped_column(String(128))
    dose: Mapped[Optional[str]] = mapped_column(String(64))
    frequency: Mapped[Optional[str]] = mapped_column(String(64))
    atc_code: Mapped[Optional[str]] = mapped_column(String(16))
    start_date: Mapped[Optional[Date]]
    duration: Mapped[Optional[str]] = mapped_column(String(64))

    patient: Mapped[Patient] = relationship(back_populates="medications")


class LabResult(Base):
    __tablename__ = "lab_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    parameter: Mapped[str] = mapped_column(String(128))
    value: Mapped[str] = mapped_column(String(64))
    unit: Mapped[Optional[str]] = mapped_column(String(32))
    normal_range: Mapped[Optional[str]] = mapped_column(String(64))
    abnormal_flag: Mapped[Optional[bool]]

    patient: Mapped[Patient] = relationship(back_populates="lab_results")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("patients.id"))
    document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("documents.id"))
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(128))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
