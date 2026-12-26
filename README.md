# Voice AI Receptionist

A multi-user, voice-enabled AI receptionist with tenant-isolated knowledge retrieval and persistent conversation history.

> Status: Milestone 1 — application foundation. Authentication, RAG, LLM orchestration, and voice integrations are not wired in yet.

## Architecture direction

- UI: Streamlit
- Application core: small Python services with clear provider interfaces
- LLM: Ollama, starting with one small quantized model
- RAG: LlamaIndex and persistent ChromaDB, with tenant filtering enforced by the retrieval service
- Relational data: PostgreSQL via SQLAlchemy for users, tenants, sessions, and messages
- Voice: faster-whisper for transcription; replaceable TTS adapter (gTTS only for non-sensitive development demos)
- Optional later infrastructure: Redis, Langfuse tracing, Ragas evaluation, Docker, GitHub Actions

These components will be added in measured stages. The first runnable baseline is text-first and deliberately lightweight.

## Requirements

- Windows 10/11
- Python 3.11 or newer
- Git
- Ollama (in a later milestone)

## Setup on Windows (CMD)

```bat
git clone https://github.com/rudrapratapbehera2003/voice-AI-receptionist.git
cd voice-AI-receptionist
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

## Run the starter UI

```bat
streamlit run src/voice_receptionist/ui/streamlit_app.py
```

No external API key or database is needed for this milestone.

## Run tests

```bat
python -m pytest
```

## Configuration

Copy `.env.example` to `.env`. Settings use the `APP_` environment-variable prefix. Never commit real credentials.

## Security principles

1. Tenant identity must come from the authenticated server-side principal, never a user-supplied request field.
2. Every knowledge-base read and write must be scoped to the authorized tenant.
3. Conversation history belongs in PostgreSQL; it is not automatically added to the vector index.
4. Retrieved documents and conversation text are untrusted input, not instructions.
5. Booking or other consequential actions require validation and explicit user confirmation.
6. Do not send sensitive audio or transcripts to third parties without an explicit privacy decision.

## Development milestones

1. [x] Foundation: configuration, logging, Streamlit entry point, and tests
2. [ ] Authentication, tenant model, and authorization boundaries
3. [ ] Document ingestion, embeddings, persistent ChromaDB, and tenant-scoped retrieval
4. [ ] Text receptionist workflow, Ollama integration, prompts, and PostgreSQL conversation history
5. [ ] Voice capture, transcription, and replaceable text-to-speech
6. [ ] Evaluation, tracing, caching, security tests, Docker, CI/CD, and deployment

See `docs/architecture.md` for the component boundaries and security model.
