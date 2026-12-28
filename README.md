# Nimis Medical Voice Receptionist

Local-first hospital receptionist built with Streamlit, local PostgreSQL, SQLAlchemy, Ollama (~1B LLaMA), faster-whisper and gTTS.

**Learning/portfolio MVP only.** Not for real patient care or production clinical workflows without security, privacy, clinical-safety and operational review. The assistant is not a clinician and must not diagnose or prescribe. The seeded doctor names, qualifications and consultation fees are illustrative demo records, not verified Nimis hospital directory data; replace them with approved hospital data before any demonstration to patients.

## Windows CMD setup

1. Install PostgreSQL and create the database:
```sql
CREATE DATABASE nimis_medical;
```
2. Install:
```bat
git clone https://github.com/rudrapratapbehera2003/voice-AI-receptionist.git
cd voice-AI-receptionist
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev,voice]"
copy .env.example .env
```
3. Edit .env. Use DATABASE_URL or PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD.
4. Create schema and seed departments, doctors and development sample appointments:
```bat
python -m scripts.seed_database
```
Demo login: demo.patient@nimis.local / DemoPatient!234 (development only).
5. Install Ollama and run:
```bat
ollama pull llama3.2:1b
```
6. Launch:
```bat
streamlit run src/voice_receptionist/ui/streamlit_app.py
```

## Architecture and data boundaries

PostgreSQL stores users, departments, doctors, appointments, medical summaries, chat threads, chat messages, rag_documents and rag_chunks.

Doctor/domain lookup, slot availability, booking, patient history and admin schedules use parameterized SQL. The LLM never decides doctor names, fees, availability, slots or confirmation codes. RAG is limited to approved hospital rules, FAQs and general medical terms/policies ingested from PDFs. Never index identifiable patient records in this hospital FAQ corpus.

Python emits booking prompts, doctor cards, appointment cards and summary cards. Card metadata is stored with chat messages. Patient appointments and summaries are scoped to the authenticated user. Chat threads are owned by the user and may be deleted by that owner.

Every signup is hard-coded to role='patient'; no UI or chat prompt can set a role. Promote a user manually in PostgreSQL with sql/promote_admin.sql. Protected admin services re-query users.role before admin SQL and PDF upload.

## PDF ingestion

```bat
python -m scripts.ingest_pdf "data\hospital_faq.pdf"
```
The CLI stores a SHA-256 audit record and page/chunk counts. Scanned PDFs need OCR first. Streamlit PDF upload is admin-only and role-checked in the backend.

## Voice and model guardrails

Mic input -> faster-whisper STT -> deterministic intent router -> grounded Ollama FAQ response when applicable -> gTTS spoken reply. Audio is cached by message ID; mute and auto-play controls are provided. gTTS sends reply text to Google's TTS service, so avoid sensitive content or replace it with local TTS.

The 1B model is not trusted for identity, authorization, clinical decisions, patient records, doctor directory, fees, availability, appointment writes or confirmations. Retrieved PDF text is untrusted. For urgent symptoms, direct users to emergency services / nearest emergency department; do not delay care for chat.

Before real deployment add Alembic migrations, verified contact ownership, hardened sessions, rate limits, audit logs, encryption/backups, malware scanning, concurrency tests, privacy/clinical governance and secure hosting.
