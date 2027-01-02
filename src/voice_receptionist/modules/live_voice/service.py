import asyncio, base64, secrets
from .schemas import ClientFrame
from voice_receptionist.modules.filler.service import FillerController


class LiveVoiceSession:
    def __init__(self, ws, session_id, principal, orchestrator, stt, tts, cleanup, stt_breaker=None, tts_breaker=None):
        self.ws = ws
        self.session_id = session_id
        self.principal = principal
        self.orchestrator = orchestrator
        self.stt = stt
        self.tts = tts
        self.cleanup = cleanup
        self.stt_breaker = stt_breaker
        self.tts_breaker = tts_breaker
        self.filler = FillerController()
        self.audio = bytearray()

    async def emit(self, event, data=None):
        await self.ws.send_json({"event": event, "data": data or {}})

    async def _dependency(self, breaker, fn, *args):
        async def invoke(): return await asyncio.to_thread(fn, *args)

        return await breaker.call(invoke) if breaker else await invoke()

    async def run(self):
        await self.ws.accept()
        await self.emit("session.ready", {"session_id": self.session_id, "mode": "audio_text"})
        try:
            while True:
                frame = ClientFrame.model_validate_json(await self.ws.receive_text())
                if frame.type == "chat.end": break
                if frame.type == "text":
                    await self._turn(frame.text or "", frame.turn_id or secrets.token_hex(6))
                elif frame.type == "audio.start":
                    self.audio.clear()
                elif frame.type == "audio.chunk" and frame.audio_b64:
                    chunk = base64.b64decode(frame.audio_b64, validate=True)
                    if len(self.audio) + len(chunk) > 12 * 1024 * 1024:
                        self.audio.clear()
                        await self.emit("assistant.error", {"message": "Audio input exceeded the 12 MB limit."})
                    else:
                        self.audio.extend(chunk)
                elif frame.type == "audio.end":
                    turn = frame.turn_id or secrets.token_hex(6)
                    await self.filler.start(turn, self.emit)
                    try:
                        text = await self._dependency(self.stt_breaker, self.stt, bytes(self.audio))
                        await self.emit("user.transcript", {"text": text, "turn_id": turn})
                        await self._turn(text, turn)
                    except Exception:
                        await self.filler.finish(turn)
                        await self.emit("assistant.error", {
                            "message": "Voice transcription is temporarily unavailable. You can type your request."})
                    finally:
                        self.audio.clear()
                elif frame.type == "form.slots":
                    result = await self.orchestrator.find_slots(self.session_id, self.principal.user_id, frame.payload)
                    await self.emit("ui.card", result)
                elif frame.type == "form.submit":
                    turn = frame.turn_id or "form"
                    await self.filler.start(turn, self.emit)
                    result = await self.orchestrator.submit_form(self.session_id, self.principal.user_id,
                                                                 dict(frame.payload))
                    await self.filler.finish(turn)
                    await self.emit("assistant.text", {"text": result["text"]})
                    if result.get("card"): await self.emit("ui.card", result["card"])
                    try:
                        audio = await self._dependency(self.tts_breaker, self.tts, result["text"])
                        await self.emit("assistant.audio", {"audio_b64": base64.b64encode(audio).decode()})
                    except Exception:
                        await self.emit("assistant.audio_unavailable", {})
        finally:
            await self.cleanup(self.session_id)
            await self.emit("session.closed", {})

    async def _turn(self, text, turn):
        await self.filler.start(turn, self.emit)
        try:
            result = await self.orchestrator.handle(self.session_id, self.principal.user_id, self.principal.role, text)
            await self.filler.finish(turn)
            await self.emit("assistant.text", {"text": result["text"], "turn_id": turn})
            if result.get("card"): await self.emit("ui.card", result["card"])
            audio = await self._dependency(self.tts_breaker, self.tts, result["text"])
            await self.emit("assistant.audio", {"audio_b64": base64.b64encode(audio).decode(), "turn_id": turn})
        except Exception:
            await self.filler.finish(turn)
            await self.emit("assistant.error", {"message": "I could not complete that request. Please try again."})
