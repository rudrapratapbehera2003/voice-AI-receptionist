from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class UICardEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["ui.card"] = "ui.card"
    card_type: Literal[
        "booking_form", "doctor_list", "appointments", "medical_summaries", "booking_confirmation", "booking_conflict", "faq_citations", "slot_list"]
    card_id: str
    title: str
    fields: dict[str, Any] = Field(default_factory=dict)
    actions: list[dict[str, str]] = Field(default_factory=list)
