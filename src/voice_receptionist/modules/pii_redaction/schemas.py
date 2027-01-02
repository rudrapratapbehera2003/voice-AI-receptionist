from pydantic import BaseModel, ConfigDict


class RedactionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    placeholders: dict[str, str]
    detected_types: list[str]
