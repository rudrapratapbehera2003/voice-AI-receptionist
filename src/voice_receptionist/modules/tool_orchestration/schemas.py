from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Literal[
        "find_doctors", "list_departments", "list_my_appointments", "list_my_medical_summaries", "book_appointment", "hospital_faq"]
    arguments: dict[str, Any] = Field(default_factory=dict)


class ValidationErrorPayload(BaseModel):
    code: Literal[
        "invalid_tool", "invalid_arguments", "unauthorized", "not_found", "dependency_unavailable", "conflict"]
    message: str
    field_errors: dict[str, list[str]] = Field(default_factory=dict)
    retryable: bool = False


class ToolResult(BaseModel):
    ok: bool
    tool: str
    handle: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    error: ValidationErrorPayload | None = None
