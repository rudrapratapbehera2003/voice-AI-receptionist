"""Registration, login, and authenticated-principal lookup."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from voice_receptionist.db.models import Tenant,User
from voice_receptionist.services.security import hash_password,verify_password
def register_user(db: Session,full_name: str,email: str,password: str,tenant_name: str) -> User:
    normalized=email.strip().lower()
    if not full_name.strip() or not tenant_name.strip() or "@" not in normalized: raise ValueError("Enter a valid name, email, and workspace name.")
    if db.scalar(select(User.id).where(User.email==normalized)) is not None: raise ValueError("An account with this email already exists.")
    tenant=Tenant(name=tenant_name.strip()); db.add(tenant); db.flush()
    user=User(tenant_id=tenant.id,email=normalized,full_name=full_name.strip(),password_hash=hash_password(password),role="owner")
    db.add(user); db.commit(); db.refresh(user); return user
def authenticate_user(db: Session,email: str,password: str):
    user=db.scalar(select(User).where(User.email==email.strip().lower(),User.is_active.is_(True)))
    return user if user and verify_password(password,user.password_hash) else None
def get_principal(db: Session,user_id: int): return db.scalar(select(User).where(User.id==user_id,User.is_active.is_(True)))
