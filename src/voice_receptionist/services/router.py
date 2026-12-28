"""Deterministic intent routing and structured card payloads."""
from datetime import date,timedelta
from sqlalchemy.orm import Session
from voice_receptionist.services.auth import is_admin
from voice_receptionist.services.medical_sql import find_doctors,patient_appointments,admin_appointments,list_departments

def route_intent(db:Session,user_id:int,message:str)->dict:
    q=message.lower().strip()
    urgent=("chest pain","can't breathe","cannot breathe","difficulty breathing","severe bleeding","unconscious","stroke symptoms","suicidal")
    if any(term in q for term in urgent):
        return {"intent":"emergency","reply":"This may need urgent medical attention. Please call your local emergency number or go to the nearest emergency department now. Do not wait for a chat response. Nimis cannot assess emergencies."}
    if any(x in q for x in ("how to book","how do i book","book an appointment","book appointment","book me","want to book","need an appointment","make an appointment","new appointment","schedule appointment","schedule me")):
        return {"intent":"booking_prompt","reply":"I can help you book an appointment. Select the button below to start the guided booking."}
    if any(x in q for x in ("my appointment","my booking","booking history","my bookings")):
        return {"intent":"patient_appointments","reply":"Here are your appointments, grouped by visit date.","data":patient_appointments(db,user_id)}
    if any(x in q for x in ("my medical history","my summary","visit summary","medical summary")):
        return {"intent":"medical_summaries","reply":"I can show the visit summaries linked to your patient account."}
    if any(x in q for x in ("appointments today","today's appointments","appointments tomorrow","tomorrow's appointments")):
        target=date.today()+(timedelta(days=1) if "tomorrow" in q else timedelta())
        if is_admin(db,user_id):
            return {"intent":"admin_appointments","reply":f"Administrator schedule for {target:%d %b %Y}.","data":admin_appointments(db,user_id,target)}
        return {"intent":"patient_appointments","reply":"Here are your own appointments, grouped by visit date.","data":patient_appointments(db,user_id)}
    if "appointment" in q or "appointments" in q:
        return {"intent":"patient_appointments","reply":"Here are your appointments, grouped by visit date.","data":patient_appointments(db,user_id)}
    doctor_terms=("doctor","doctors","specialist","cardiologist","dermatologist","neurologist","orthopedic","orthopaedic","gynecologist","gynaecologist","pediatrician")
    if any(x in q for x in doctor_terms):
        specialty=None
        aliases={"cardiologist":"cardiology","dermatologist":"dermatology","neurologist":"neurology",
                 "orthopedic":"orthopedics","orthopaedic":"orthopedics","orthopaedics":"orthopedics","gynecologist":"gynecology",
                 "gynaecologist":"gynecology","pediatrician":"pediatrics"}
        for term in ("cardiology","cardiologist","dermatology","dermatologist","neurology","neurologist","orthopedics","orthopaedics","orthopedic","orthopaedic","gynecology","gynaecology","gynecologist","gynaecologist","pediatrics","pediatrician"):
            if term in q: specialty=aliases.get(term,term); break
        doctors=find_doctors(db,specialty)
        return {"intent":"doctor_directory","reply":"These are the doctors listed in the hospital directory." if doctors else "I couldn't find a matching doctor in the current directory. Please contact reception.","data":[dict(x) for x in doctors]}
    if "department" in q or "specialty" in q or "speciality" in q:
        return {"intent":"department_directory","reply":"These are the departments available at Nimis.","data":[dict(x) for x in list_departments(db)]}
    return {"intent":"rag_or_llm","reply":""}
