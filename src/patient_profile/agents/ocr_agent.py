"""OCR and text extraction agent leveraging Docling and LayoutLMv3."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import docling


@dataclass
class OcrResult:
    text: str
    layout_tokens: list[dict[str, Any]]
    metadata: dict[str, Any]


class OcrExtractionAgent:
    def __init__(self, *, layout_model: str) -> None:
        self.layout_model = layout_model
        self._pipeline = docling.OCRPipeline()

    def run(self, path: Path) -> OcrResult:
        doc = self._pipeline.process_file(str(path))
        metadata = {"pages": doc.page_count}
        tokens = [
            {
                "text": token.text,
                "bbox": token.bbox,
                "confidence": token.confidence,
                "page": token.page_number,
            }
            for token in doc.tokens
        ]
        extracted_text = "\n".join(page.text for page in doc.pages)
        return OcrResult(text=extracted_text, layout_tokens=tokens, metadata=metadata)
