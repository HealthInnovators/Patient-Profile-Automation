# Architecture & Implementation Notes

## 1. Multi-Agent Pipeline

```
Upload → Document Intake → OCR & Layout → MedGemma Extraction → Cross-Validation →
Confidence Attribution → Profile Builder → Patient Review → Doctor Approval
```

Each agent is encapsulated under `patient_profile/agents` and exposes a simple `run(...) -> Result` API so that the pipeline orchestrator can be replaced with workflows such as Celery chains, LangGraph, or AWS Step Functions.

| Agent | Responsibilities | Key Tech |
|-------|-----------------|----------|
| DocumentIntakeAgent | media validation, enhancement (deskew, denoise), heuristic doc classification | OpenCV, Docling filters |
| OcrExtractionAgent | convert PDFs/images to text, tokens, layout metadata | Docling OCR, LayoutLMv3 |
| MedicalNlpExtractionAgent | run MedGemma to produce structured JSON | Google MedGemma via Vertex AI |
| CrossValidationAgent | dedupe, normalize units, ontology mapping | SNOMED CT, ICD-10, ATC services |
| ConfidenceScoringAgent | attach provenance + highlight boxes | doc tokens + UI viewer |
| ProfileBuilderAgent | persist profile, compute summary/timeline | SQLAlchemy + Postgres |
| VoiceNotePipeline | process speech transcripts directly | Browser MediaRecorder, ASR, MedGemma |

## 2. Data Model

The SQLAlchemy models mirror the recommended schema from the product brief:

- `patients` – core demographics + insurance metadata
- `documents` – ingestion provenance and raw extraction JSON
- `medical_history`, `medications`, `lab_results` – normalized clinical entities with codes and scores
- `audit_logs` – tracks edits, manual overrides, and verification outcomes for compliance

Alembic migrations can be generated from these models before production deployments.

## 3. API Surface

- `POST /api/documents/upload?patient_id=123` → accepts `multipart/form-data`. The request instantly persists the file and starts the agent chain (synchronously or via FastAPI background task / queue). Returns an `UploadedDocument` payload that the UI can poll against.
- `POST /api/documents/voice-note` → accepts `FormData` for transcript text and/or recorded audio. Voice jobs run through the same extraction/validation/streaming steps with provenance.
- `GET /api/patients/{id}/profile` → fetches the most recent structured view (doctors’ dashboard).

Additional endpoints to add next:

1. `GET /api/documents/{id}` – preview extracted JSON + page thumbnails
2. `POST /api/patients/{id}/verify` – patient confirms, edits, or rejects low-confidence fields
3. `POST /api/patients/{id}/reprocess` – re-run extraction on new uploads or after algorithm boosts

## 4. Background Execution

The current orchestrator (`PatientProfilePipeline`) can run inline for demo purposes. For scale:

- Emit an event to Redis Streams / RabbitMQ after upload
- Consume with Celery workers that instantiate the same agents
- Persist intermediate agent status rows for UI progress bars
- Push notifications (WebSocket/SSE) when verification tasks are ready

**Implemented:** RabbitMQ queue `ppa.document_ingest` with `patient_profile.queue.worker` consumer. Jobs include `{patient_id, document_id, path}` so distributed workers can run the exact same pipeline. Status events are fanned out via Redis Pub/Sub and replayed over SSE.

## 5. AI/ML Integration Notes

- **Docling OCR** – handles PDFs and scanned images uniformly. Replace placeholder pipeline with GPU-backed deployment for throughput.
- **LayoutLMv3** – improves table detection (lab reports) and handwriting segmentation. The `OcrExtractionAgent` exposes token metadata for downstream highlight rendering.
- **MedGemma** – integrate via Vertex AI `GenerativeModel`. Use adapters/fine-tunes for healthcare-specific prompts. Log prompts/responses for auditing.
- **Ontology Mapping** – integrate with open-source FHIR Terminology Server or commercial SNOMED/ICD-10 APIs. The `CrossValidationAgent` already has hooks where normalization should occur.

## 6. UI/UX Hooks

- Patient upload screen polls `/documents/upload` status and renders preview cards (demographics, meds, labs). Users can edit inline and submit.
- Doctor dashboard surfaces the AI-generated timeline, summary, vitals, and outstanding verification requests (confidence < 0.8).
- Each field references `source_document_id` + `highlight_region`, enabling “View source” overlays.
- Next.js demo UI sits in `frontend/` showing drag/drop, live agent feed, verification cards, and a mobile-first microphone widget.

## 7. Hallucination Evaluation Harness

- Dataset format (`docs/evaluations/hallucination_samples.json`) stores `raw_text` or `document_path` with `ground_truth`.
- Run `python -m patient_profile.evaluation.hallucination <dataset>` to compute hallucination rate & recall across medical history/meds/labs.
- Integrate with CI to fail builds when hallucination rate regresses, or hook up to real doc fixtures plus Vertex AI eval metrics.

## 8. Next Steps

1. Wire up storage (S3/GCS) and CDN-backed thumbnail service.
2. Harden MedGemma prompts + connect the evaluation harness to a larger annotated corpus.
3. Implement diff-based re-extraction (version control) when patients upload new docs.
4. Add RBAC + audit trail for doctor edits and approvals.
5. Expand the React/Next.js UI into the full patient + doctor workflow with sockets for approvals.
6. Replace placeholder ASR/transcription service with HIPAA-compliant Whisper/Vertex AI deployment and add multilingual support.
