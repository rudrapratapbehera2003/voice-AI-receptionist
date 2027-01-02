import secrets
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from voice_receptionist.modules.live_voice.service import LiveVoiceSession


def receptionist_router(orchestrator_factory, authenticate, stt, tts, cleanup, stt_breaker=None, tts_breaker=None):
    router = APIRouter()

    @router.websocket("/ws/receptionist")
    async def receptionist_socket(ws: WebSocket):
        principal = await authenticate(ws)
        if not principal:
            await ws.close(code=4401)
            return
        sid = secrets.token_urlsafe(18)
        orchestrator = orchestrator_factory(principal)
        session = LiveVoiceSession(ws, sid, principal, orchestrator, stt, tts, cleanup.purge, stt_breaker, tts_breaker)
        try:
            await session.run()
        except WebSocketDisconnect:
            await cleanup.purge(sid)

    return router
