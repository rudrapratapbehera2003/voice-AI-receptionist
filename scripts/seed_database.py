"""Idempotent development seeding. Run: python -m scripts.seed_database"""
from datetime import date, time, timedelta
from sqlalchemy import text
from voice_receptionist.db.session import init_db, open_session
from voice_receptionist.services.auth import register_patient

DEPARTMENTS = [("Cardiology", "Heart and cardiovascular care"), ("Dermatology", "Skin, hair and nail care"),
               ("Neurology", "Brain and nervous system care"), ("Orthopedics", "Bone and joint care"),
               ("Pediatrics", "Child health"), ("Gynecology", "Women's health"), ("General Medicine", "Primary care")]
DOCTORS = [("Dr. Ananya Das", "MBBS, MD", "Cardiology", 600),
           ("Dr. S. Mohanty", "MBBS, DM Cardiology", "Cardiology", 800),
           ("Dr. Rohan Patnaik", "MBBS, MD", "Dermatology", 500), ("Dr. Meera Rao", "MBBS, MD", "Neurology", 700),
           ("Dr. Arjun Behera", "MBBS, MS", "Orthopedics", 600), ("Dr. Priya Nair", "MBBS, MD", "Pediatrics", 500),
           ("Dr. Kavita Sen", "MBBS, MS", "Gynecology", 600), ("Dr. Amit Kumar", "MBBS, MD", "General Medicine", 400)]


def main():
    init_db()
    with open_session() as db:
        for name, desc in DEPARTMENTS:
            db.execute(text(
                "INSERT INTO departments(name,description) VALUES(CAST(:name AS VARCHAR),:description) ON CONFLICT(name) DO NOTHING"),
                       {"name": name, "description": desc})
        db.commit()
        for name, qual, dept, fee in DOCTORS:
            db.execute(text("""INSERT INTO doctors(full_name,qualification,specialization,department_id,consultation_fee,is_active)
    SELECT CAST(:name AS VARCHAR),CAST(:qual AS VARCHAR),CAST(:dept AS VARCHAR),id,CAST(:fee AS NUMERIC(10,2)),TRUE
    FROM departments WHERE name=CAST(:dept AS VARCHAR)
    AND NOT EXISTS(SELECT 1 FROM doctors WHERE full_name=CAST(:name AS VARCHAR))"""),
                       {"name": name, "qual": qual, "dept": dept, "fee": fee})
        db.commit()
        demo = db.execute(text("SELECT id FROM users WHERE email='demo.patient@nimis.local'")).scalar()
        if not demo: demo = register_patient(db, "Demo Patient", "demo.patient@nimis.local", "+919999900001",
                                             "DemoPatient!234").id
        count = db.execute(text("SELECT count(*) FROM appointments WHERE user_id=:uid"), {"uid": demo}).scalar_one()
        if not count:
            doctors = db.execute(text("SELECT id,department_id FROM doctors ORDER BY id LIMIT 3")).all()
            for i, (doctor_id, department_id) in enumerate(doctors):
                db.execute(text("""INSERT INTO appointments(confirmation_code,user_id,patient_name,patient_phone,doctor_id,department_id,visit_date,slot_time,status,created_at)
     VALUES(CAST(:code AS VARCHAR),:uid,'Demo Patient','+919999900001',:doctor,:department,:day,:slot,'confirmed',CURRENT_TIMESTAMP)"""),
                           {"code": f"NIM-DEMO-{i + 1:03d}", "uid": demo, "doctor": doctor_id,
                            "department": department_id,
                            "day": date.today() + timedelta(days=(-2, 0, 2)[i]), "slot": time(10 + i, 0)})
            db.commit()
    print("Seed complete. Demo: demo.patient@nimis.local / DemoPatient!234")


if __name__ == "__main__": main()
