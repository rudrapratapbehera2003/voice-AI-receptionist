from pydantic import BaseModel, ConfigDict, Field


class CardEmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    card_type: str
    title: str
    fields: dict = Field(default_factory=dict)
    actions: list[dict] = Field(default_factory=list)
