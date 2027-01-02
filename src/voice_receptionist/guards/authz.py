from sqlalchemy import text
from sqlalchemy.orm import Session


def require_patient(db: Session, user_id: int) -> dict:
    row = db.execute(text("SELECT id,role,is_active FROM users WHERE id=:uid"), {"uid": user_id}).mappings().first()
    if not row or not row["is_active"] or row["role"] != "patient": raise PermissionError(
        "An active patient session is required.")
    return dict(row)


def require_receptionist_admin(db: Session, user_id: int) -> dict:
    row = db.execute(text("SELECT id,role,is_active FROM users WHERE id=:uid"), {"uid": user_id}).mappings().first()
    if not row or not row["is_active"] or row["role"] != "admin": raise PermissionError(
        "Administrator authorization failed.")
    return dict(row)
