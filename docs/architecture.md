# Initial architecture

## Target request path
1. Streamlit accepts text or audio and calls an application service.
2. Authentication resolves a server-side user and tenant context.
3. The receptionist service selects an allowed workflow.
4. Retrieval returns evidence only from the authorized tenant.
5. Dialogue combines the request, bounded history, and retrieved evidence.
6. Conversation data is persisted in PostgreSQL.
7. Optional voice adapters transcribe input and synthesize output.

## Package boundaries
- core: validated settings, logging, and health information.
- ui: Streamlit presentation only.
- services: use-case orchestration (next milestones).
- repositories: persistence boundaries (next milestones).
- providers: replaceable LLM, embedding, transcription, and TTS integrations (next milestones).

## Tenant isolation
Tenant identity is established only after authentication, never from a user-supplied tenant field. Every relational and vector query must be scoped server-side. Prompt instructions are not access control. Add cross-tenant negative tests before considering retrieval complete.

## Resource strategy
Start text-only with one small local model; do not run separate router and dialogue models concurrently on an 8 GB machine. Use persistent Chroma storage when vector indexing is introduced. Conversation history remains in the relational store, not automatically in the vector index. Redis, tracing, evaluation, and speech dependencies are deferred until measured need.
