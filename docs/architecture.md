# Architecture and request flow

## Implemented MVP

- **UI:** Streamlit.
- **Identity:** workspace registration and sign-in; password hashes use PBKDF2-HMAC-SHA256.
- **Relational persistence:** SQLAlchemy models for tenants, users, documents, chunks, conversations, messages, and appointment requests. SQLite is the local default; PostgreSQL is supported through `APP_DATABASE_URL`.
- **Ingestion:** text extraction, overlapping chunking, and tenant-tagged relational persistence.
- **Retrieval:** keyword overlap, with tenant constraints on both chunk and parent document.
- **Generation:** Ollama `/api/chat`; if unavailable, return source chunks or a no-evidence response.
- **Voice:** optional faster-whisper CPU transcription and gTTS synthesis.

## Chat flow

1. Streamlit reads the authenticated user ID from its session state.
2. The user record is loaded from the database; its tenant ID becomes the workspace context.
3. Conversation access is checked against both tenant ID and user ID.
4. The user message is persisted.
5. Retrieval selects only chunks/documents belonging to that tenant.
6. Retrieved text is passed to Ollama as untrusted reference context.
7. The assistant response is persisted and displayed.

## Tenant isolation

Never accept a tenant ID from a browser form or model output. Resolve it from the signed-in user record. Every tenant-owned query must include tenant scope. Conversation access must also check the owning user. Keep negative cross-tenant tests. UI visibility alone is not authorization.

## Current retrieval limitation

The MVP uses keyword overlap, not dense vector similarity. This avoids installing a large embedding stack on a modest Windows laptop and keeps the first release runnable without another model. The retrieval module is isolated so persistent ChromaDB and an embedding provider can replace or augment it later.

## Production hardening required

Use Alembic migrations instead of `create_all`; add email verification, password reset, login throttling, hardened session/CSRF controls, audit logs, malware scanning, backups, observability, rate limits, and security testing. Configure HTTPS and managed PostgreSQL. Review data retention and third-party voice processing before using real customer data.
