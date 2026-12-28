"""Compatibility facade for the Nimis appointment SQL service."""
from voice_receptionist.services.medical_sql import create_booking, patient_appointments, available_slots
__all__=["create_booking","patient_appointments","available_slots"]
