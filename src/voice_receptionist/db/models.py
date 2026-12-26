"""Tenant-aware relational models."""
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from voice_receptionist.db.base import Base

def utcnow(): return datetime.now(timezone.utc)
class Tenant(Base):
    __tablename__="tenants"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(160))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    users: Mapped[list["User"]]=relationship(back_populates="tenant")
class User(Base):
    __tablename__="users"
    __table_args__=(UniqueConstraint("tenant_id","email",name="uq_tenant_email"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    email: Mapped[str]=mapped_column(String(320),index=True)
    full_name: Mapped[str]=mapped_column(String(160))
    password_hash: Mapped[str]=mapped_column(String(256))
    role: Mapped[str]=mapped_column(String(30),default="owner")
    is_active: Mapped[bool]=mapped_column(Boolean,default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    tenant: Mapped[Tenant]=relationship(back_populates="users")
class Document(Base):
    __tablename__="documents"
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    filename: Mapped[str]=mapped_column(String(255))
    content_type: Mapped[str]=mapped_column(String(120),default="text/plain")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class DocumentChunk(Base):
    __tablename__="document_chunks"
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    document_id: Mapped[int]=mapped_column(ForeignKey("documents.id",ondelete="CASCADE"),index=True)
    chunk_index: Mapped[int]=mapped_column(Integer)
    content: Mapped[str]=mapped_column(Text)
class Conversation(Base):
    __tablename__="conversations"
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    title: Mapped[str]=mapped_column(String(200),default="New conversation")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,onupdate=utcnow)
class Message(Base):
    __tablename__="messages"
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    conversation_id: Mapped[int]=mapped_column(ForeignKey("conversations.id",ondelete="CASCADE"),index=True)
    role: Mapped[str]=mapped_column(String(20))
    content: Mapped[str]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class Appointment(Base):
    __tablename__="appointments"
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant_id: Mapped[int]=mapped_column(ForeignKey("tenants.id",ondelete="CASCADE"),index=True)
    customer_name: Mapped[str]=mapped_column(String(160))
    phone: Mapped[str]=mapped_column(String(40))
    requested_at: Mapped[str]=mapped_column(String(40))
    purpose: Mapped[str]=mapped_column(String(500),default="General enquiry")
    status: Mapped[str]=mapped_column(String(30),default="requested")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
