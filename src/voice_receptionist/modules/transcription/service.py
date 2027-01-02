from io import BytesIO
from functools import lru_cache
from voice_receptionist.core.config import get_settings


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(get_settings().whisper_model, device="cpu", compute_type="int8")


def transcribe_bytes(audio: bytes) -> str:
    if not audio: raise ValueError("Audio payload is empty.")
    stream = BytesIO(audio)
    stream.name = "receptionist-audio.webm"
    segments, _ = _model().transcribe(stream, vad_filter=True)
    return " ".join(x.text.strip() for x in segments).strip()


async def transcribe_upload(client, audio: bytes, filename="audio.webm", content_type="audio/webm"):
    """Send a named stream tuple metadata_errors is never passed to open or multipart helpers."""
    stream = BytesIO(audio)
    stream.name = filename
    return await client.audio.transcriptions.create(file=(filename, stream, content_type), model="whisper-1")
