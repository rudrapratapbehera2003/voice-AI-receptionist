from pydantic import BaseModel, ConfigDict


class AudioInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    audio: bytes
    content_type: str = "audio/wav"
    filename: str = "audio.wav"


class Transcript(BaseModel):
    text: str
    language: str | None = None
