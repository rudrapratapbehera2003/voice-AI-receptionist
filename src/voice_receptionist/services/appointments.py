"""Tenant-scoped enquiry and appointment request management."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from voice_receptionist.db.models import Appointment
def create_appointment(db: Session,tenant_id: int,customer_name: str,phone: str,requested_at: str,purpose: str):
    if not customer_name.strip() or not phone.strip() or not requested_at.strip(): raise ValueError("Customer name, phone, and requested date/time are required.")
    item=Appointment(tenant_id=tenant_id,customer_name=customer_name.strip(),phone=phone.strip(),requested_at=requested_at.strip(),purpose=purpose.strip() or "General enquiry")
    db.add(item); db.commit(); db.refresh(item); return item
def list_appointments(db: Session,tenant_id: int): return list(db.scalars(select(Appointment).where(Appointment.tenant_id==tenant_id).order_by(Appointment.created_at.desc())))
def update_appointment_status(db: Session,tenant_id: int,appointment_id: int,status: str):
    if status not in {"requested","confirmed","cancelled","completed"}: raise ValueError("Invalid appointment status.")
    item=db.scalar(select(Appointment).where(Appointment.id==appointment_id,Appointment.tenant_id==tenant_id))
    if item is None: return False
    item.status=status; db.commit(); return True
