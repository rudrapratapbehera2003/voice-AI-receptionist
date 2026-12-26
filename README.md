# Voice AI Receptionist

A multi-user receptionist workspace with account authentication, tenant-scoped business documents, persisted conversations, Ollama-powered answers, enquiry/appointment tracking, and optional voice input/output.

**Status: working MVP, not production-hardened.** Retrieval currently uses keyword overlap in the relational database, not vector embeddings. ChromaDB, Redis semantic caching, Langfuse, and Ragas are not wired in yet.

## Implemented

- Workspace registration and sign-in with salted PBKDF2-HMAC-SHA256 password hashes.
- Separate tenant/workspace isolation for documents, chunks, conversations, messages, and appointment requests.
- TXT, Markdown, CSV ingestion; PDF and DOCX extraction using installed parsers; chunking and deletion.
- Ollama chat generation with a grounded keyword-retrieval context. If Ollama is unavailable, the app returns matching source text or clearly says it has no evidence.
- Persistent conversation history; appointment/enquiry tracking with customer name, mobile number, requested time, details, and status.
- Optional faster-whisper CPU transcription and gTTS synthesis adapters.
- SQLite local default and PostgreSQL URL support through SQLAlchemy.
- Tests, GitHub Actions workflow, and Dockerfile.

## Windows setup (CMD)

Requires Python 3.11+ and Git.

```bat
git clone https://github.com/rudrapratapbehera2003/voice-AI-receptionist.git
cd voice-AI-receptionist
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
copy .env.example .env
```

**Important:** `pip install -e ".[dev]"` installs the project in editable mode and registers the `voice_receptionist` package. This fixes the Streamlit `ModuleNotFoundError`. The entry point also adds the local `src` folder to `sys.path` when run directly.

Start the UI:

```bat
streamlit run src/voice_receptionist/ui/streamlit_app.py
```

Run tests:

```bat
python -m pytest
```

## Enable Ollama (optional)

Install <https://ollama.com/> and run:

```bat
ollama pull llama3.2:3b
```

Keep Ollama running. Without it, the application still runs and uses its source-text fallback.

## Optional formats and voice

PDF/DOCX parsers are included in project dependencies. For local speech transcription install `pip install faster-whisper` (larger package; tiny CPU model is used). For speech synthesis install `pip install gTTS`. gTTS sends text to Google's service; do not use it for sensitive conversations unless approved. Whisper runs locally after its model is available.

## Configuration

Copy `.env.example` to `.env`. Settings use the `APP_` prefix. Default database: `sqlite:///./data/voice_receptionist.db`. For PostgreSQL set `APP_DATABASE_URL` to a URL such as `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. Never commit `.env`, database files, or secrets.

## Workflow

1. Create a workspace and owner account.
2. Upload business information under **Knowledge base**.
3. Ask questions under **Chat**; retrieved chunks are restricted to the current workspace.
4. Start Ollama for generated answers. Without it, matching evidence is displayed directly.
5. Record customer requests under **Appointments**. A request is not confirmed until a workspace user explicitly changes its status.

## Security and known limitations

Tenant identity is loaded from the signed-in user record, not accepted from a form. Tenant-owned queries include tenant scope; conversations are additionally scoped to their owner. Retrieved text is untrusted reference material. The LLM cannot itself confirm a booking.

This is a functional learning/portfolio MVP, not a hosted SaaS security certification. Before public deployment add email verification, password reset, login rate limiting, hardened session/CSRF controls, Alembic migrations, audit logs, malware scanning, stronger parser limits, backups, monitoring, and a security review. Use HTTPS and managed PostgreSQL. Vector embeddings/ChromaDB, Redis, Langfuse, Ragas, team invitations, and email workflows remain future integrations.

See [docs/architecture.md](docs/architecture.md).
