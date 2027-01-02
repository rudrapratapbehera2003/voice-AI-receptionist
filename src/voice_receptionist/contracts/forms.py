from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookingForm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_name: str = Field(min_length=2, max_length=160)
    patient_phone: str = Field(min_length=8, max_length=24)
    slot_ref: str = Field(pattern=r"^slot_ref_[A-Za-z0-9_-]+$")

    @field_validator("patient_name")
    @classmethod
    def clean_name(cls, v): return " ".join(v.split())

    @field_validator("patient_phone")
    @classmethod
    def clean_phone(cls, v):
        value = "".join(c for c in v if c.isdigit() or c == "+")
        if len(value) < 8: raise ValueError("Enter a valid mobile number")
        return value


class FormHydration(BaseModel):
    form: str
    values: dict[str, str | None]
    missing_fields: list[str] = Field(default_factory=list)
    requires_confirmation: bool = True
    session_ref: str
