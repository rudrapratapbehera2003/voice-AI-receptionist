from datetime import datetime, timedelta
from sqlalchemy import text
from sqlalchemy.orm import Session


class AppointmentConflict(Exception):
    def __init__(self, code, message, conflicting_ref=None):
        self.code = code
        self.message = message
        self.conflicting_ref = conflicting_ref
        super().__init__(message)


class AppointmentsRepository:
    def __init__(self, db: Session):
        self.db = db

    def assert_no_overlap(self, patient_id, doctor_id, start, duration_minutes):
        end = start + timedelta(minutes=duration_minutes)
        row = self.db.execute(text("""SELECT id FROM appointments WHERE status IN ('pending','confirmed')
   AND (user_id=:patient OR doctor_id=:doctor)
   AND (visit_date+slot_time)<:end_at
   AND (visit_date+slot_time+make_interval(mins=>COALESCE(duration_minutes,30)))>:start_at
   LIMIT 1 FOR UPDATE"""), {"patient": patient_id, "doctor": doctor_id, "start_at": start, "end_at": end}).first()
        if row: raise AppointmentConflict("appointment_overlap",
                                          "An active appointment already overlaps this time. Choose another slot.")

    def create(self, patient_id, doctor_id, department_id, patient_name, patient_phone, visit_date, slot_time,
               confirmation_code, duration_minutes=30):
        start = datetime.combine(visit_date, slot_time)
        try:
            self.db.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
                            {"key": f"nimis:{patient_id}:{doctor_id}:{visit_date}"})
            self.assert_no_overlap(patient_id, doctor_id, start, duration_minutes)
            row = self.db.execute(text("""INSERT INTO appointments(confirmation_code,user_id,patient_name,patient_phone,doctor_id,department_id,
    visit_date,slot_time,duration_minutes,status,created_at)
    VALUES(:code,:uid,:name,:phone,:doctor,:department,:day,:slot,:duration,'confirmed',CURRENT_TIMESTAMP)
    RETURNING id,confirmation_code,visit_date,slot_time,status"""),
                                  {"code": confirmation_code, "uid": patient_id, "name": patient_name,
                                   "phone": patient_phone, "doctor": doctor_id,
                                   "department": department_id, "day": visit_date, "slot": slot_time,
                                   "duration": duration_minutes}).mappings().one()
            self.db.commit()
            return dict(row)
        except AppointmentConflict:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            sqlstate = getattr(getattr(exc, "orig", None), "sqlstate", None)
            if sqlstate in ("23P01", "40001", "23505"):
                raise AppointmentConflict("appointment_overlap",
                                          "An active appointment already overlaps this time. Choose another slot.") from exc
            raise
