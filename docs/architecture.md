# Nimis architecture

1. Streamlit authenticates a patient and retains only the user ID in session state.
2. Every rerun reloads user/role from PostgreSQL. Protected admin service calls re-query role again.
3. Deterministic Python intent routing handles doctor directory, patient self-service, booking prompts, admin schedule and FAQ.
4. Doctor, slot, appointment and summary data use parameterized SQL.
5. Approved hospital PDFs are chunked into rag_chunks; keyword retrieval supplies bounded evidence to Ollama.
6. Assistant text and card metadata are persisted in chat_messages.
7. Optional faster-whisper handles microphone transcription. gTTS speaks replies unless muted; generated audio is cached by message ID.

## Authorization invariants
- Signup always writes role='patient'; role is never accepted from a form or model.
- Admin SQL and PDF upload call is_admin(db,user_id) and read the current PostgreSQL role.
- Patient appointment queries scope by authenticated user_id; summaries by patient_id.
- Chat read/delete verifies thread ownership.

## LLM boundary
LLM is only used for short FAQ language grounded in approved hospital documents. It cannot create cards, write appointments, invent doctors/fees/slots/confirmations, or retrieve patient history. PDF content is untrusted reference data. Never index patient records in the FAQ corpus.

## Local footprint
Ollama llama3.2:1b, 2048 context, temperature 0.1 and output limit 220 tokens. Whisper tiny uses CPU/int8. gTTS is remote; use local TTS for strict data locality.
