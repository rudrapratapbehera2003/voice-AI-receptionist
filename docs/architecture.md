# Receptionist architecture

The active request path is implemented under `src/voice_receptionist/modules`. A browser obtains a short-lived HMAC ticket from the authenticated Streamlit session and opens `/ws/receptionist`. The API re-reads the current patient role from PostgreSQL before accepting the connection.

1. Text or chunked microphone audio arrives through the WebSocket.
2. Audio is passed to the transcription adapter; raw text is PII-redacted before model invocation.
3. Ollama receives only a system policy, redacted user text and JSON tool schemas. Tool names/arguments are validated by Pydantic.
4. Tool orchestration calls the receptionist appointment service or hybrid RAG. Domain records and PKs stay in SQL/repository code.
5. The token vault creates session-scoped `doctor_ref_*`, `slot_ref_*`, and `appt_ref_*` handles. Only authorized display fields are emitted to UI cards.
6. Booking requires a UI form submission with explicit confirmation. A repository transaction checks conflicts; PostgreSQL exclusion constraints independently reject doctor and patient overlaps.
7. Every assistant text result is synthesized to audio. Fillers are thresholded and cancelled on completion.
8. Session end purges the vault and form memory. No chat messages or audio are stored in PostgreSQL.

## Modules

- `live_voice`: WebSocket frame/session transport.
- `pii_redaction`: regex scrubbing plus injectable local NER.
- `hybrid_rag`: PDF parsing/chunking/embedding, pgvector dense retrieval, BM25, RRF, optional reranker and citations.
- `tool_orchestration`: Ollama function calling and strict Pydantic validation.
- `appointment`: patient directory, slot and booking services.
- `token_vault`: session-only references for raw rows/PII.
- `form_memory`: session-only form values and vault references.
- `circuit_breaker`: CLOSED/OPEN/HALF_OPEN with timeout/retry/fallback.
- `filler`: cancellable threshold filler task per turn.
- `card_emitter`: trusted backend result to `ui.card`.
- `transcription`: explicit named stream / multipart tuple.
- `session_cleanup`: purges session memory.

No doctor-side portal is part of this architecture.
