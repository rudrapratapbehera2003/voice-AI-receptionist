"""Parameterized SQL services for Nimis hospital operations."""
from datetime import date,time
from secrets import token_hex
from sqlalchemy import text,bindparam,Date as SQLDate,Time as SQLTime
from sqlalchemy.orm import Session
from voice_receptionist.services.auth import is_admin
SLOTS=[time(9,0),time(9,30),time(10,0),time(10,30),time(11,0),time(11,30),time(14,0),time(14,30),time(15,0),time(15,30),time(16,0)]

def list_departments(db:Session):
    return list(db.execute(text("SELECT id,name,description FROM departments ORDER BY name")).mappings())

def find_doctors(db:Session,specialty:str|None=None):
    pattern=f"%{(specialty or '').lower()}%"
    query=text("""SELECT d.id,d.full_name,d.qualification,d.specialization,d.consultation_fee,
        dep.id AS department_id,dep.name AS department
        FROM doctors d JOIN departments dep ON dep.id=d.department_id
        WHERE d.is_active=TRUE AND (CAST(:specialty AS VARCHAR) IS NULL OR lower(dep.name) LIKE :pattern OR lower(d.specialization) LIKE :pattern)
        ORDER BY dep.name,d.full_name""")
    return list(db.execute(query,{"specialty":specialty,"pattern":pattern}).mappings())

def available_slots(db:Session,doctor_id:int,visit_date:date):
    if visit_date<date.today(): return []
    slot_query=text("""SELECT slot_time FROM appointments WHERE doctor_id=:doctor_id
        AND visit_date=:visit_date AND status<>'cancelled'""").bindparams(bindparam("visit_date",type_=SQLDate()))
    raw=db.execute(slot_query,{"doctor_id":doctor_id,"visit_date":visit_date}).scalars()
    taken={time.fromisoformat(x) if isinstance(x,str) else x for x in raw}
    return [x.strftime("%H:%M") for x in SLOTS if x not in taken]

def create_booking(db:Session,patient_id:int,patient_name:str,patient_phone:str,doctor_id:int,visit_date:date,slot_time:time):
    doctor=db.execute(text("SELECT id,department_id FROM doctors WHERE id=:id AND is_active=TRUE"),{"id":doctor_id}).mappings().first()
    if not doctor: raise ValueError("That doctor is not currently available.")
    if not patient_name.strip() or len(patient_phone.strip())<8: raise ValueError("Enter a valid patient name and mobile number.")
    if visit_date<date.today(): raise ValueError("Please choose today or a future date.")
    if slot_time.strftime("%H:%M") not in available_slots(db,doctor_id,visit_date):
        raise ValueError("That slot is already booked. Please choose another available time.")
    code="NIM-"+token_hex(3).upper()
    try:
        insert=text("""INSERT INTO appointments
        (confirmation_code,user_id,patient_name,patient_phone,doctor_id,department_id,visit_date,slot_time,status,created_at)
        VALUES(:code,:uid,:name,:phone,:doctor,:department,:day,:slot,'confirmed',CURRENT_TIMESTAMP)
        RETURNING id,confirmation_code,patient_name,patient_phone,visit_date,slot_time,status""").bindparams(
            bindparam("day",type_=SQLDate()),bindparam("slot",type_=SQLTime()))
        row=db.execute(insert,{"code":code,"uid":patient_id,"name":patient_name.strip(),"phone":patient_phone.strip(),"doctor":doctor_id,
         "department":doctor["department_id"],"day":visit_date,"slot":slot_time}).mappings().one()
        db.commit(); return dict(row)
    except Exception:
        db.rollback()
        raise ValueError("This slot was just booked by someone else. Select another available slot.")

def patient_appointments(db:Session,patient_id:int):
    rows=db.execute(text("""SELECT a.id,a.confirmation_code,a.patient_name,a.patient_phone,a.visit_date,a.slot_time,a.status,
        d.full_name AS doctor,dep.name AS department FROM appointments a
        JOIN doctors d ON d.id=a.doctor_id JOIN departments dep ON dep.id=a.department_id
        WHERE a.user_id=:uid
        ORDER BY a.visit_date,a.slot_time"""),{"uid":patient_id}).mappings()
    result={"Past":[],"Today":[],"Upcoming":[]}; today=date.today()
    for row in rows:
        item=dict(row); day=row["visit_date"]
        if isinstance(day,str): day=date.fromisoformat(day)
        result["Past" if day<today else "Today" if day==today else "Upcoming"].append(item)
    return result

def patient_summaries(db:Session,patient_id:int):
    return list(db.execute(text("""SELECT id,appointment_id,summary_text,created_at FROM medical_summaries
        WHERE patient_id=:pid ORDER BY created_at DESC"""),{"pid":patient_id}).mappings())

def admin_appointments(db:Session,admin_user_id:int,target_date:date):
    if not is_admin(db,admin_user_id): raise PermissionError("Admin access is required.")
    return list(db.execute(text("""SELECT a.id,a.confirmation_code,a.patient_name,a.patient_phone,a.visit_date,a.slot_time,a.status,
        d.full_name AS doctor,dep.name AS department FROM appointments a
        JOIN doctors d ON d.id=a.doctor_id JOIN departments dep ON dep.id=a.department_id
        WHERE a.visit_date=:day ORDER BY a.slot_time"""),{"day":target_date}).mappings())
