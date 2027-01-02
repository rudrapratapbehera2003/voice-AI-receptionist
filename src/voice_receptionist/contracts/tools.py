from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class ValidatedToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Literal["find_doctors", "list_departments", "list_my_appointments", "book_appointment", "hospital_faq"]
    arguments: dict[str, Any]


class ToolValidationFailure(BaseModel):
    code: str
    message: str
    field_errors: dict[str, list[str]] = Field(default_factory=dict)


class OpaqueToolResponse(BaseModel):
    ok: bool
    tool: str
    result_ref: str | None = None
    public_summary: str = ""
    display_fields: dict[str, Any] = Field(default_factory=dict)
    error: ToolValidationFailure | None = None
