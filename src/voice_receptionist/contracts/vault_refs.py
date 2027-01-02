from pydantic import BaseModel, ConfigDict, Field


class VaultRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ref: str = Field(pattern=r"^(slot|appt|doctor|summary)_ref_[A-Za-z0-9_-]+$")
    kind: str
    expires_at: float
