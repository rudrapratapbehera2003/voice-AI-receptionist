from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class VaultEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ref: str
    kind: str
    display: dict[str, Any] = Field(default_factory=dict)
