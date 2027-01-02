from pathlib import Path
import json
from urllib.request import Request, urlopen
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from sqlalchemy import text
from voice_receptionist.api.ws_receptionist import receptionist_router
from voice_receptionist.api.security import verify_ws_ticket, Principal
from voice_receptionist.db.session import open_session
from voice_receptionist.modules.token_vault.service import TokenVault
from voice_receptionist.modules.form_memory.service import FormMemory
from voice_receptionist.modules.session_cleanup.service import SessionCleanup
from voice_receptionist.modules.appointment.service import AppointmentService
from voice_receptionist.modules.tool_orchestration.service import ToolOrchestrator
from voice_receptionist.modules.pii_redaction.service import PIIRedactor, LocalSpacyNER
from voice_receptionist.modules.hybrid_rag.service import HybridRAG
from voice_receptionist.modules.hybrid_rag.pgvector_repository import PgVectorRepository
from voice_receptionist.modules.circuit_breaker.service import CircuitBreaker
from voice_receptionist.modules.transcription.service import transcribe_bytes
from voice_receptionist.services.ollama_tools import call_tools
from voice_receptionist.services.voice import synthesize_speech
from voice_receptionist.core.config import get_settings


class Embedder:
    """Small local Ollama embedding model all-minilm returns 384 dimensions."""

    def __call__(self, value):
        cfg = get_settings()
        body = json.dumps({"model": cfg.ollama_embedding_model, "prompt": value}).encode()
        req = Request(cfg.ollama_base_url.rstrip("/") + "/api/embeddings", data=body,
                      headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=45) as response:
                return json.loads(response.read().decode())["embedding"]
        except Exception as exc:
            raise RuntimeError("Local Ollama embedding model is unavailable.") from exc


def create_app():
    app = FastAPI(title="Nimis Receptionist WebSocket API", version="0.4.0")
    vault = TokenVault()
    forms = FormMemory()
    cleanup = SessionCleanup(vault, forms)
    appointments = AppointmentService(vault)
    rag = HybridRAG(PgVectorRepository(open_session), Embedder())
    llm_breaker = CircuitBreaker("ollama", threshold=3, timeout=95)
    db_breaker = CircuitBreaker("postgres-tools", threshold=3, timeout=15)
    vector_breaker = CircuitBreaker("pgvector", threshold=3, timeout=60)
    stt_breaker = CircuitBreaker("faster-whisper", threshold=3, timeout=60)
    tts_breaker = CircuitBreaker("gtts", threshold=3, timeout=20)

    def orchestrator_factory(principal):
        return ToolOrchestrator(open_session, call_tools, appointments, rag, vault, forms,
                                llm_breaker=llm_breaker, tool_breaker=db_breaker, vector_breaker=vector_breaker,
                                redactor=PIIRedactor(LocalSpacyNER()))

    async def authenticate(ws: WebSocket):
        principal = verify_ws_ticket(ws.query_params.get("ticket", ""))
        if not principal or principal.role != "patient": return None
        with open_session() as db:
            row = db.execute(text("SELECT role,is_active FROM users WHERE id=:uid"),
                             {"uid": principal.user_id}).mappings().first()
            if not row or not row["is_active"] or row["role"] != "patient": return None
            return Principal(user_id=principal.user_id, role=row["role"])

    app.include_router(receptionist_router(orchestrator_factory, authenticate, transcribe_bytes, synthesize_speech,
                                           cleanup, stt_breaker, tts_breaker))

    @app.get("/health")
    def health():
        return {"status": "ok", "agent": "nimis-receptionist"}

    @app.get("/receptionist")
    def receptionist_client(ticket: str):
        return FileResponse(Path(__file__).resolve().parents[1] / "static" / "receptionist.html",
                            media_type="text/html", headers={"Cache-Control": "no-store"})

    return app


app = create_app()
