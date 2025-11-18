# Patient Profile Automation

This repository provides a reference implementation for a multi-agent pipeline that turns any uploaded medical document (PDFs, scans, prescriptions, lab reports, discharge summaries, insurance cards, wearable summaries, etc.) into a structured, zero-typing patient profile.

Patients upload historical records one time and the platform auto-populates demographics, history, medications, vitals, labs, lifestyle, and insurance details. Doctors receive a validated summary, provenance, and a review queue for any low-confidence fields.

## Key Capabilities

- **Document Intake Agent** – validates and enhances PDF/image quality, detects rotation/blur, and classifies the document (prescription, lab, discharge, etc.).
- **OCR & Layout Agent** – uses Docling OCR + LayoutLMv3 style tokenization for text + positional metadata across PDFs, scans, and handwritten notes.
- **Clinical NLP Agent (MedGemma)** – extracts demographics, history, medications, labs, vitals, lifestyle attributes, and timelines with confidence scores.
- **Cross-Validation Agent** – normalizes units, deduplicates conflicting values, maps ICD-10/SNOMED/ATC codes, and highlights outstanding issues.
- **Confidence + Provenance Agent** – stamps each field with a score, originating doc ID, and highlight coordinates so doctors can click “show source”.
- **Profile Builder Agent** – persists structured data, creates doctor-facing summaries, risk scores, and pending verification lists.
- **Doctor + Patient UI hooks** – FastAPI endpoints for uploading files, viewing extracted previews, and fetching the auto-populated profile.
- **Voice capture** – patients can dictate their current complaint through the mic; transcripts route through the same MedGemma + validation steps with provenance.

## Repository Layout

```
├── README.md
├── docs/
│   └── ARCHITECTURE.md
├── pyproject.toml
├── src/
│   └── patient_profile/
│       ├── agents/                # Multi-agent implementations
│       ├── api/                   # FastAPI routers (uploads, profiles)
│       ├── db/                    # SQLAlchemy models + sessions
│       ├── schemas/               # Pydantic models for structured outputs
│       ├── services/              # Pipeline orchestration
│       ├── utils/                 # File helpers
│       └── main.py                # FastAPI entrypoint
└── tests/
```

## Getting Started

1. **Install dependencies** (uv recommended):
   ```bash
   uv venv && source .venv/bin/activate
   uv pip install -e .[dev]
   ```
2. **Configure environment** – copy `.env.example` (create one) and set `PPA_DATABASE_URL`, `PPA_REDIS_URL`, `PPA_MEDGEMMA_MODEL`, etc.
3. **Run services**:
   - Postgres (Docker compose snippet in docs)
   - Redis for task queue / event stream
4. **Start API**:
   ```bash
   uvicorn patient_profile.main:app --reload
   ```
5. **Start the RabbitMQ worker** (when `PPA_QUEUE_BACKEND=rabbitmq`):
   ```bash
   python -m patient_profile.queue.worker
   ```
6. **Upload document** via `POST /api/documents/upload?patient_id=123` with multipart form data.
7. **Speak current symptoms** via `POST /api/documents/voice-note` (FormData: `patient_id`, optional `transcript`, optional `audio`).
8. **Stream agent statuses** over SSE: `GET /api/documents/{doc_id}/stream`.
9. **Fetch structured profile** via `GET /api/patients/{patient_id}/profile` after processing completes.
10. (Optional) **Launch the Next.js UI**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Extending the Agents

- Replace placeholder MedGemma call with actual Vertex AI (or Google GenAI) invocation using HIPAA-compliant routing.
- Plug LayoutLMv3 checkpoints (HuggingFace) into the OCR agent for improved layout understanding.
- Wire the `CrossValidationAgent` to SNOMED CT / ICD-10 terminology services for stricter ontology enforcement.
- RabbitMQ-backed workers are included; switch to `PPA_QUEUE_BACKEND=rabbitmq` to offload uploads to distributed consumers.
- Voice notes share the same queue + SSE infrastructure, with a dedicated `/api/documents/voice-note` entry point and microphone-enabled React widget tailored for phones.

## Evaluation Harness for Hallucination Tracking

- Dataset lives under `docs/evaluations/hallucination_samples.json`. Add additional ground-truth pairs here.
- Run `python -m patient_profile.evaluation.hallucination docs/evaluations/hallucination_samples.json` to compute macro hallucination + recall scores.
- Pass `--full-pipeline` to evaluate the entire Doc Intake → OCR → Extraction stack when you have real PDFs/images on disk.

## Real-Time Agent Status Streaming

- Uploading a file now persists a `documents` row, queues a RabbitMQ job, and immediately returns a `status_stream_url`.
- Clients create an `EventSource` to `/api/documents/{doc_id}/stream` to observe each agent's state (`running`, `completed`, `failed`) with timestamps and errors.
- The `StatusPublisher` keeps a Redis-backed history so late subscribers instantly replay prior events before live streaming.

## React/Next.js Upload + Verification UI

- Located in `frontend/` (Next.js App Router). Set `NEXT_PUBLIC_API_BASE_URL` to your FastAPI host.
- `UploadForm` sends files directly to `/api/documents/upload`.
- `StatusFeed` opens the SSE stream to visualize multi-agent progress in real time.
- `VerificationPanel` fetches the profile and highlights `pending_verification` fields with confidence badges and provenance references so patients/doctors can accept or edit the AI output.

## UI Considerations

The API responds with agent statuses, structured data, and provenance metadata that power the following UI surfaces:

- **Patient upload screen** with drag/drop, progress, auto-populated preview cards, and “Verify & Submit”.
- **Doctor dashboard** showing the AI-generated summary, timeline, confidence chips, and outstanding verification tasks.
- **Mobile-first mic capture** with tap-to-record controls, live timers, editable transcripts, and responsive cards that fit on small screens.

See `docs/ARCHITECTURE.md` for detailed flows, sequence diagrams, database schema, and backlog items for production hardening—including the queue topology, SSE/voice flows, and evaluation harness ideas.
