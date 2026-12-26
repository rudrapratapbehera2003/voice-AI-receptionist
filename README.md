# Voice AI Receptionist

A multi-user, voice-enabled AI receptionist with tenant-isolated knowledge retrieval, conversation history, and extensible voice and LLM providers.

## Project status

Early development. The first milestone establishes a lightweight, testable application foundation before authentication, RAG, voice, and deployment are added.

## Planned capabilities

- Tenant-aware user accounts and authorization
- Knowledge-base ingestion and retrieval with tenant isolation
- Text-first receptionist workflow, followed by speech-to-text and text-to-speech
- Persistent conversation history
- Appointment and enquiry workflows with explicit confirmation for consequential actions
- Evaluation, tracing, automated tests, and containerized deployment

## Local development

The initial implementation targets Windows and modest hardware. Start with a text-only baseline and one small local Ollama model; add speech and optional infrastructure after measuring resource use.

Detailed setup instructions will be added as the implementation lands.
