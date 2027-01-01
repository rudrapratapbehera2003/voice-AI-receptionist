# Nimis Medical Voice Receptionist

A receptionist-only, PostgreSQL-backed voice and text assistant. This refactor removes persistent conversation history and routes domain actions through schema-validated LLM tool calls. It does not build doctor-side access or portals.

> Learning/portfolio implementation. Do not use for real patient care without independent security, privacy, clinical-safety and operational review. Nimis is not a clinician and must not diagnose or prescribe. Seed doctor records are fictional demo data.

## Architecture

```text
Patient browser (text + microphone)
  -> FastAPI WebSocket /ws/receptionist
  -> authenticated short-lived ticket + receptionist session scope
  -> PII redaction / optional NER (before model, retrieval and logs)
  -> Ollama function calling (Pydantic-validated tool name and arguments)
  -> tool orchestration
       -> appointment module -> parameterized repository -> PostgreSQL
       -> hybrid RAG -> dense pgvector + BM25 -> RRF -> optional reranker
  -> token vault (opaque doctor_ref_*, slot_ref_*, appt_ref_*)
  -> card emitter -> ui.card events
  -> text + TTS audio events
  -> session cleanup (vault + form memory purged)
```

Each capability owns a module with `service.py` and `schemas.py`: live_voice, pii_redaction, hybrid_rag, tool_orchestration, appointment, token_vault, form_memory, circuit_breaker, filler, card_emitter, transcription and session_cleanup. Shared contracts live under `contracts/`; auth boundaries under `guards/`; SQL under `repositories/`.

## Windows setup

1. Install PostgreSQL 16+ and create `nimis_medical`.
2. Install Python 3.11+ and dependencies:

```bat
git clone https://github.com/rudrapratapbehera2003/voice-AI-receptionist.git
cd voice-AI-receptionist
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev,voice]"
copy .env.example .env
```

3. Configure `.env`: PostgreSQL URL, Ollama settings, `WS_TICKET_SECRET` (long random value), and `NIMIS_API_BASE_URL`.
4. Install PostgreSQL extensions `vector` and `btree_gist` (pgvector must be installed on the PostgreSQL server). Create tables and apply the refactor migration:

```bat
python -m scripts.seed_database
psql -U postgres -d nimis_medical -f sql/20270101_receptionist_refactor.sql
```

If using an existing database, back it up before migration. The migration intentionally drops legacy `chat_threads` and `chat_messages`; conversation history is not retained.
5. Start Ollama:

```bat
ollama pull llama3.2:1b
ollama serve
```

7. Start API and Streamlit in separate CMD windows:

```bat
.venv\Scripts\activate
uvicorn voice_receptionist.api.app:app --host 127.0.0.1 --port 8000
```

```bat
.venv\Scripts\activate
streamlit run src/voice_receptionist/ui/streamlit_app.py
```

Sign in through Streamlit and open the live receptionist link. Browser microphone permission is required. The ticket is short-lived and one-use.

## Tools, PII and cards

The model receives redacted text and function schemas, not database rows. Doctor lookup and appointment listing are parameterized SQL operations. Booking is never executed by the LLM: it can only open the booking form. The backend validates the form and writes only after the patient submits with `confirmed=true`. UI cards are built by Python from backend results. Vault handles are session-bound and expire; raw IDs are never included in LLM prompts.

PII redaction has deterministic email/phone/ID/address scrubbing and an injectable NER callback for person names and additional entity classes. Configure a locally hosted NER adapter before claiming complete name/address coverage. The authenticated principal is held separately from redacted text.

## Appointment conflict guarantees

The repository performs a transaction-scoped overlap query and advisory lock. PostgreSQL exclusion constraints independently reject overlapping active appointments for the same doctor and for the same patient, including bookings across different doctors. A conflict is returned as a structured `booking_conflict` card. Cancelled appointments do not block a slot.

## Hybrid RAG

`modules/hybrid_rag/ingest.py` parses PDFs, chunks text, applies the injected embedder and upserts metadata + embeddings. `PgVectorRepository` supplies dense cosine search and metadata-filtered chunks. BM25 is computed over the filtered corpus; RRF fuses rankings and an optional reranker can refine the result. Citations carry filename, page and chunk reference. The default embedder is `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions). Keep patient records out of this corpus; ingest approved public hospital policies/FAQs only.

## Runtime behavior and limitations

The WebSocket supports text frames and chunked microphone frames; it runs STT when the audio segment ends, then tool orchestration and TTS. This is a turn-based streaming transport, not true simultaneous full-duplex speech generation: faster-whisper, Ollama tool calls and gTTS are request/response components. Replace the injected STT/LLM/TTS adapters with streaming providers for partial transcripts, token streaming and interruptible speech. The filler controller cancels pending filler tasks on final responses. Circuit breakers cover LLM, DB tool calls, vector search, STT and TTS.

`metadata_errors` is not passed to `open()` or multipart helpers. Audio upload uses a named `BytesIO` stream and an explicit multipart tuple. The seed script uses explicit PostgreSQL casts for string and numeric bind parameters. Correct seed command: `python -m scripts.seed_database`.

No chat text, audio, or card transcript is written to PostgreSQL. Form memory and vault entries are process-memory-only and purged when the WebSocket ends. Core domain data (appointments, users, summaries, approved RAG documents/chunks) remains persistent.

Before production: add Alembic migrations, distributed session/vault storage with guaranteed TTL, robust NER, contact verification, audit controls for domain writes, encrypted backups, rate limiting, monitoring, concurrency/integration tests, local TTS, provider-specific streaming adapters and clinical/privacy governance.
