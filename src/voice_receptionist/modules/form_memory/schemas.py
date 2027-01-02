from pydantic import BaseModel, ConfigDict, Field


class FormMemoryRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str
    values: dict[str, str | None] = Field(default_factory=dict)
