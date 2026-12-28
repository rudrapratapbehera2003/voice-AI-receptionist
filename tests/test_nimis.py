from datetime import date,timedelta,time
import pytest
from sqlalchemy import create_engine,update
from sqlalchemy.orm import sessionmaker
from voice_receptionist.db.base import Base
from voice_receptionist.db import models  # noqa
from voice_receptionist.db.models import User,Department,Doctor,Appointment
from voice_receptionist.services.auth import register_patient,is_admin
from voice_receptionist.services.medical_sql import find_doctors,available_slots,create_booking,patient_appointments,admin_appointments
from voice_receptionist.services.router import route_intent

def session():
    engine=create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(engine)()

def test_signup_is_always_patient_and_admin_is_database_backed():
    db=session()
    user=register_patient(db,"Test Patient","patient@example.com","+919876543210","StrongPass123")
    assert user.role=="patient"
    assert not is_admin(db,user.id)
    db.execute(update(User).where(User.id==user.id).values(role="admin")); db.commit()
    assert is_admin(db,user.id)
    db.close()

def test_doctor_directory_and_booking_use_database_records():
    db=session()
    patient=register_patient(db,"Test Patient","p@example.com","+919876543210","StrongPass123")
    dept=Department(name="Cardiology",description="Heart care"); db.add(dept); db.flush()
    doctor=Doctor(department_id=dept.id,full_name="Dr. Test",qualification="MD",specialization="Cardiology",consultation_fee=500)
    db.add(doctor); db.commit()
    found=find_doctors(db,"cardiology")
    assert len(found)==1 and found[0]["full_name"]=="Dr. Test"
    assert route_intent(db,patient.id,"Who is the cardiologist?")["intent"]=="doctor_directory"
    day=date.today()+timedelta(days=1)
    slots=available_slots(db,doctor.id,day)
    booking=create_booking(db,patient.id,patient.full_name,patient.phone,doctor.id,day,time.fromisoformat(slots[0]))
    assert booking["confirmation_code"].startswith("NIM-")
    assert slots[0] not in available_slots(db,doctor.id,day)
    assert route_intent(db,patient.id,"appointments tomorrow")["intent"]=="patient_appointments"
    db.close()

def test_patient_appointments_are_scoped_to_authenticated_user_and_admin_is_guarded():
    db=session()
    owner=register_patient(db,"Owner","owner@example.com","+911111111111","OwnerPassword123")
    other=register_patient(db,"Other","other@example.com","+922222222222","OtherPassword123")
    dep=Department(name="Neurology",description="Nervous system"); db.add(dep); db.flush()
    doc=Doctor(department_id=dep.id,full_name="Dr. Secure",qualification="MD",specialization="Neurology",consultation_fee=400)
    db.add(doc); db.flush()
    db.add(Appointment(confirmation_code="NIM-OWNED1",user_id=owner.id,patient_name=owner.full_name,
        patient_phone=owner.phone,doctor_id=doc.id,department_id=dep.id,visit_date=date.today()+timedelta(days=1),
        slot_time=time(9,0),status="confirmed"))
    db.commit()
    own=patient_appointments(db,owner.id)
    others=patient_appointments(db,other.id)
    assert len(own["Upcoming"])==1
    assert sum(map(len,others.values()))==0
    with pytest.raises(PermissionError): admin_appointments(db,other.id,date.today())
    db.close()
