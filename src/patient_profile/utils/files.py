"""Helpers for working with uploaded files."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import BinaryIO

from fastapi import UploadFile

from patient_profile.config import settings


def sha256sum(buffer: bytes) -> str:
    return hashlib.sha256(buffer).hexdigest()


def persist_upload(uploaded_file: UploadFile, *, destination: Path | None = None) -> Path:
    destination = destination or settings.upload_dir / uploaded_file.filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    hasher = hashlib.sha256()
    with destination.open("wb") as out_file:
        while chunk := uploaded_file.file.read(1024 * 1024):
            out_file.write(chunk)
            hasher.update(chunk)

    uploaded_file.file.seek(0)
    return destination


def compute_sha256_from_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()
