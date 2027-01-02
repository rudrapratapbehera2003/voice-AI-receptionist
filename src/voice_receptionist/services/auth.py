"""Patient-first authentication. Role is never accepted from the client."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from voice_receptionist.db.models import User
from voice_receptionist.services.security import hash_password, verify_password


def register_patient(db: Session, full_name: str, email: str, phone: str, password: str) -> User:
    full_name, email, phone = full_name.strip(), email.strip().lower(), phone.strip()
    if not full_name or "@" not in email or len(phone) < 8 or len(password) < 10:
        raise ValueError("Enter a name, valid email, mobile number, and password of at least 10 characters.")
    if db.scalar(select(User.id).where((User.email == email) | (User.phone == phone))):
        raise ValueError("An account already exists with this email or mobile number.")
    user = User(full_name=full_name, email=email, phone=phone, password_hash=hash_password(password), role="patient")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str):
    user = db.scalar(select(User).where(User.email == email.strip().lower(), User.is_active.is_(True)))
    return user if user and verify_password(password, user.password_hash) else None


def refresh_principal(db: Session, user_id: int):
    return db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))


def is_admin(db: Session, user_id: int) -> bool:
    # Always read the current role from PostgreSQL never trust Streamlit session state.
    role = db.scalar(select(User.role).where(User.id == user_id, User.is_active.is_(True)))
    return role == "admin"
