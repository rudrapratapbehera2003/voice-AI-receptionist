from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class SlotQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doctor_ref: str
    visit_date: date
    duration_minutes: int = Field(default=30, ge=10, le=240)


class AppointmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_name: str = Field(min_length=2, max_length=160)
    patient_phone: str = Field(min_length=8, max_length=24)
    slot_ref: str = Field(pattern=r"^slot_ref_[A-Za-z0-9_-]+$")


class BookingConflict(BaseModel):
    code: str = "appointment_overlap"
    message: str
    card_type: str = "booking_conflict"
    retryable: bool = True


class AppointmentHandle(BaseModel):
    appointment_ref: str
    confirmation_code: str | None = None
    display: dict
