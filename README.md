# Nimis Medical Voice Receptionist

Receptionist-only, PostgreSQL-backed voice and text assistant. Domain actions use schema-validated LLM tool calls. No doctor-side access or portal is included.

> Learning/portfolio implementation only. Do not use for real patient care without independent security, privacy, clinical-safety and operational review. Nimis is not a clinician and must not diagnose or prescribe. Seed doctor records are fictional demo data.

## Architecture

```text
Patient browser -> FastAPI WebSocket -> signed short-lived patient ticket
 -> PII redaction + local NER -> Ollama function calling / Pydantic validation
 -> appointment SQL or hybrid RAG (pgvector + BM25 + RRF + optional reranker)
 -> token vault (doctor_ref_*, slot_ref_*, appt_ref_*) -> Python ui.card events
 -> assistant text + TTS audio -> session cleanup (vault/form memory purge)
```

Each capability owns `service.py` and `schemas.py` under `modules/`: live_voice, pii_redaction, hybrid_rag, tool_orchestration, appointment, token_vault, form_memory, circuit_breaker, filler, card_emitter, transcription and session_cleanup. Shared Pydantic contracts are under `contracts/`, authorization boundaries under `guards/`, and parameterized SQL under `repositories/`.

## Windows setup

1. Install PostgreSQL 16+ and create database `nimis_medical`.
2. Install Python 3.11+:

```bat
git clone https://github.com/rudrapratapbehera2003/voice-AI-receptionist.git
cd voice-AI-receptionist
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev,voice]"
copy .env.example .env
```

3. Configure `.env`: PostgreSQL URL (or PG* variables), Ollama settings, `WS_TICKET_SECRET` (long random value), and `NIMIS_API_BASE_URL`.
4. Install PostgreSQL extensions `vector` and `btree_gist` on the PostgreSQL server. Create/seed the domain tables and apply the refactor migration:

```bat
python -m scripts.seed_database
psql -U postgres -d nimis_medical -f sql/20270101_receptionist_refactor.sql
```

Back up an existing database before migration. The migration drops legacy `chat_threads` and `chat_messages`; conversation history is not retained.
5. Start Ollama and download the local chat and embedding models:

```bat
ollama pull llama3.2:1b
ollama pull all-minilm
ollama serve
```

6. Start the API and Streamlit in separate CMD windows:

```bat
.venv\Scripts\activate
uvicorn voice_receptionist.api.app:app --host 127.0.0.1 --port 8000
```

```bat
.venv\Scripts\activate
streamlit run src/voice_receptionist/ui/streamlit_app.py
```

Sign in through Streamlit and open the live receptionist link. The browser microphone permission is required. The HMAC ticket is short-lived and one-use.

## PII and tools

PII scrubbing runs before model invocation and retrieval. Email, Indian mobile numbers, common patient IDs and street addresses are deterministically masked. A local spaCy NER adapter detects PERSON/GPE/LOC/FAC when installed:

```bat
pip install -e ".[ner]"
python -m spacy download en_core_web_sm
```

The authenticated principal is held separately from redacted text. Raw database rows and primary keys never enter model prompts. Doctor, slot and appointment references are opaque and session-bound. Tool arguments are validated; Python emits UI cards from backend results. Booking is never performed by the LLM: the patient selects a doctor and slot, reviews the form, and submits explicit confirmation.

## Hybrid PDF ingestion

Only a PostgreSQL-verified admin can run the ingestion CLI. Replace the example user ID with the account you manually promoted in PostgreSQL:

```bat
python -m scripts.ingest_hybrid_pdf "data\hospital_faq.pdf" 12
```

The script parses PDFs, chunks text, redacts PII, embeds with Ollama `all-minilm` (384 dimensions), upserts vectors and metadata, and writes a `rag_documents` audit row. Dense cosine search uses pgvector; BM25 runs over metadata-filtered chunks; RRF fuses results and an optional reranker can refine them. Citations include filename, page and chunk reference. Ingest approved hospital policies/FAQs only, never identifiable patient records. Scanned PDFs need OCR first.

## Appointment conflict guarantees

The appointment service checks conflicts transactionally. PostgreSQL exclusion constraints independently reject overlapping active appointments for the same doctor and the same patient, including overlaps across different doctors. Cancelled appointments do not block a slot. Conflicts return a structured `booking_conflict` card.

## Voice, persistence and limitations

The browser sends text and chunked microphone frames over WebSocket. Audio is transcribed automatically when the user stops recording; no manual transcribe button is used. Every assistant reply is sent as text and synthesized audio. Fillers are thresholded and race-safe; circuit breakers cover LLM, DB tool calls, vector search, STT and TTS.

**Current voice transport is turn-based, not true simultaneous full-duplex streaming.** faster-whisper transcribes after an audio segment ends, Ollama tool calls return request/response, and gTTS returns a completed audio buffer. The WebSocket is bidirectional and accepts audio chunks, but partial transcripts, token streaming and interruptible speech require streaming STT/LLM/TTS adapters. gTTS also sends text to Google's service.

`metadata_errors` is never passed to `open()` or multipart helpers. The transcription adapter uses an explicit named `BytesIO` stream and multipart tuple. The seed script uses explicit PostgreSQL casts for `:name`, `:qual`, `:dept` and `:fee`. Correct seed command: `python -m scripts.seed_database`.

No chat text, audio, or card transcript is stored in PostgreSQL. Form memory and vault entries are process-memory-only and purged when the WebSocket ends. Persistent records are limited to users, departments, doctors, appointments, medical summaries and approved RAG documents/chunks.

Before production: add Alembic migrations, distributed session/vault storage with guaranteed TTL, contact verification, audit controls for domain writes, encrypted backups, rate limits, monitoring, concurrency/integration tests, local TTS, provider-specific streaming adapters and clinical/privacy governance.
