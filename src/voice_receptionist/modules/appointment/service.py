from datetime import date, time, datetime, timedelta
from secrets import token_hex
from sqlalchemy import text
from voice_receptionist.repositories.appointments_repo import AppointmentsRepository
from voice_receptionist.modules.appointment.schemas import AppointmentRequest
from voice_receptionist.guards.authz import require_patient


class AppointmentService:
    def __init__(self, vault):
        self.vault = vault

    def find_doctors(self, db, session_id, query=None):
        rows = db.execute(text("""SELECT d.id,d.full_name,d.qualification,d.specialization,d.consultation_fee,dep.id AS department_id,dep.name AS department
   FROM doctors d JOIN departments dep ON dep.id=d.department_id WHERE d.is_active=TRUE
   AND (CAST(:q AS VARCHAR) IS NULL OR lower(dep.name) LIKE :pattern OR lower(d.specialization) LIKE :pattern)
   ORDER BY dep.name,d.full_name LIMIT 30"""), {"q": query, "pattern": f"%{(query or '').lower()}%"}).mappings()
        out = []
        for row in rows:
            raw = dict(row)
            display = {k: raw[k] for k in ("full_name", "qualification", "specialization", "department")}
            display["consultation_fee"] = float(raw["consultation_fee"])
            ref = self.vault.put(session_id, "doctor", raw, display)
            out.append({"doctor_ref": ref, **display})
        return out

    def departments(self, db):
        return [dict(x) for x in db.execute(text("SELECT name,description FROM departments ORDER BY name")).mappings()]

    def available_slots(self, db, session_id, user_id, doctor_ref, visit_date, duration_minutes=30):
        require_patient(db, user_id)
        doctor = self.vault.resolve(session_id, doctor_ref, "doctor")
        if visit_date < date.today(): return []
        rows = db.execute(text("""SELECT doctor_id,user_id,slot_time,COALESCE(duration_minutes,30) AS duration_minutes
   FROM appointments WHERE visit_date=:day AND status IN ('pending','confirmed') AND (doctor_id=:doctor OR user_id=:uid)"""),
                          {"day": visit_date, "doctor": doctor["id"], "uid": user_id}).mappings()
        occupied = [(x["doctor_id"], x["user_id"], x["slot_time"], int(x["duration_minutes"])) for x in rows]
        result = []
        for hour in range(9, 17):
            for minute in (0, 30):
                start = time(hour, minute)
                begin = datetime.combine(visit_date, start)
                end = begin + timedelta(minutes=duration_minutes)
                if visit_date == date.today() and begin <= datetime.now(): continue
                conflict = False
                for doc_id, uid, slot, mins in occupied:
                    other_start = datetime.combine(visit_date, slot)
                    other_end = other_start + timedelta(minutes=mins)
                    if begin < other_end and end > other_start and (
                            doc_id == doctor["id"] or uid == user_id): conflict = Truebreak
                if not conflict:
                    raw = {"doctor_id": doctor["id"], "department_id": doctor["department_id"],
                           "doctor_name": doctor["full_name"],
                           "department": doctor["department"], "visit_date": visit_date, "slot_time": start,
                           "duration_minutes": duration_minutes}
                    display = {"doctor": doctor["full_name"], "department": doctor["department"],
                               "visit_date": str(visit_date), "slot_time": start.strftime("%H:%M")}
                    ref = self.vault.put(session_id, "slot", raw, display)
                    result.append({"slot_ref": ref, **display})
        return result

    def patient_appointments(self, db, session_id, user_id):
        require_patient(db, user_id)
        rows = db.execute(text("""SELECT a.id,a.confirmation_code,a.patient_name,a.patient_phone,a.visit_date,a.slot_time,a.status,
   d.full_name AS doctor,dep.name AS department FROM appointments a JOIN doctors d ON d.id=a.doctor_id
   JOIN departments dep ON dep.id=a.department_id WHERE a.user_id=:uid ORDER BY a.visit_date,a.slot_time"""),
                          {"uid": user_id}).mappings()
        out = []
        for row in rows:
            raw = dict(row)
            display = {k: (str(v) if k in ("visit_date", "slot_time") else v) for k, v in raw.items() if
                       k not in ("id", "patient_phone")}
            ref = self.vault.put(session_id, "appt", raw, display)
            out.append({"appointment_ref": ref, **display})
        return out

    def patient_summaries(self, db, session_id, user_id):
        require_patient(db, user_id)
        rows = db.execute(text("""SELECT id,appointment_id,summary_text,created_at FROM medical_summaries
   WHERE patient_id=:uid ORDER BY created_at DESC"""), {"uid": user_id}).mappings()
        out = []
        for row in rows:
            raw = dict(row)
            display = {"summary_text": raw["summary_text"], "created_at": str(raw["created_at"])}
            ref = self.vault.put(session_id, "summary", raw, display)
            out.append({"summary_ref": ref, **display})
        return out

    def book(self, db, session_id, user_id, payload):
        require_patient(db, user_id)
        req = AppointmentRequest.model_validate(payload)
        slot = self.vault.resolve(session_id, req.slot_ref, "slot")
        if slot["visit_date"] < date.today(): raise ValueError("Choose today or a future date.")
        code = "NIM-" + token_hex(4).upper()
        row = AppointmentsRepository(db).create(user_id, slot["doctor_id"], slot["department_id"], req.patient_name,
                                                req.patient_phone,
                                                slot["visit_date"], slot["slot_time"], code, slot["duration_minutes"])
        display = {"confirmation_code": row["confirmation_code"], "status": row["status"],
                   "visit_date": str(row["visit_date"]),
                   "slot_time": str(row["slot_time"]), "doctor": slot["doctor_name"], "department": slot["department"],
                   "patient_name": req.patient_name, "patient_phone": "••••" + req.patient_phone[-4:]}
        ref = self.vault.put(session_id, "appt", row, display)
        return {"appointment_ref": ref, **display}
