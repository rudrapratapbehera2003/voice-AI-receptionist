from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field


class ClientFrame(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["text", "audio.start", "audio.chunk", "audio.end", "form.slots", "form.submit", "chat.end"]
    turn_id: str | None = None
    text: str | None = None
    audio_b64: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class ServerEvent(BaseModel):
    event: str
    data: dict[str, Any] = Field(default_factory=dict)
