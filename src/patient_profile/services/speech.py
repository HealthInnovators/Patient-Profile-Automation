"""Speech-to-text service abstraction."""
from __future__ import annotations

from pathlib import Path


class SpeechToTextService:
    """Placeholder ASR client that would wrap Whisper/Vertex AI in production."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or "placeholder-asr"

    def transcribe(self, audio_path: Path | None, *, fallback: str | None = None) -> str:
        if fallback:
            return fallback
        if not audio_path:
            raise ValueError("Audio path is required when no fallback transcript provided.")
        # TODO: integrate with Whisper/Vertex AI; returning stub for now.
        return "Transcription pending integration"
