"""Nimis hospital domain schema."""
from datetime import datetime
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, JSON, String, Text, Time, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from voice_receptionist.db.base import Base

class User(Base):
    __tablename__="users"
    __table_args__=(CheckConstraint("role IN ('patient','admin')",name="ck_users_role"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    full_name: Mapped[str]=mapped_column(String(160),nullable=False)
    email: Mapped[str]=mapped_column(String(320),unique=True,index=True,nullable=False)
    phone: Mapped[str]=mapped_column(String(24),unique=True,index=True,nullable=False)
    password_hash: Mapped[str]=mapped_column(String(256),nullable=False)
    role: Mapped[str]=mapped_column(String(16),default="patient",server_default=text("'patient'"),nullable=False)
    is_active: Mapped[bool]=mapped_column(Boolean,default=True,nullable=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)

class Department(Base):
    __tablename__="departments"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(100),unique=True,nullable=False)
    description: Mapped[str|None]=mapped_column(Text)

class Doctor(Base):
    __tablename__="doctors"
    id: Mapped[int]=mapped_column(primary_key=True)
    department_id: Mapped[int]=mapped_column(ForeignKey("departments.id"),index=True,nullable=False)
    full_name: Mapped[str]=mapped_column(String(160),nullable=False)
    qualification: Mapped[str]=mapped_column(String(200),default="")
    specialization: Mapped[str]=mapped_column(String(160),default="")
    consultation_fee: Mapped[int]=mapped_column(Integer,default=0)
    is_active: Mapped[bool]=mapped_column(Boolean,default=True,nullable=False)
    department: Mapped[Department]=relationship()

class Appointment(Base):
    __tablename__="appointments"
    id: Mapped[int]=mapped_column(primary_key=True)
    confirmation_code: Mapped[str]=mapped_column(String(16),unique=True,index=True,nullable=False)
    user_id: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"),index=True)
    patient_name: Mapped[str]=mapped_column(String(160),nullable=False)
    patient_phone: Mapped[str]=mapped_column(String(24),index=True,nullable=False)
    doctor_id: Mapped[int]=mapped_column(ForeignKey("doctors.id"),index=True,nullable=False)
    department_id: Mapped[int]=mapped_column(ForeignKey("departments.id"),index=True,nullable=False)
    visit_date: Mapped[object]=mapped_column(Date,nullable=False)
    slot_time: Mapped[object]=mapped_column(Time,nullable=False)
    status: Mapped[str]=mapped_column(String(20),default="confirmed",nullable=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)
    doctor: Mapped[Doctor]=relationship()
    department: Mapped[Department]=relationship()
    __table_args__=(
        CheckConstraint("status IN ('confirmed','cancelled','completed','pending')",name="ck_appointment_status"),
        Index("uq_active_doctor_slot","doctor_id","visit_date","slot_time",unique=True,
              postgresql_where=text("status <> 'cancelled'"),sqlite_where=text("status <> 'cancelled'")),
        Index("ix_appointment_patient_date","user_id","visit_date"),
    )

class MedicalSummary(Base):
    __tablename__="medical_summaries"
    id: Mapped[int]=mapped_column(primary_key=True)
    patient_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    appointment_id: Mapped[int|None]=mapped_column(ForeignKey("appointments.id",ondelete="SET NULL"))
    summary_text: Mapped[str]=mapped_column(Text,nullable=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)

class ChatThread(Base):
    __tablename__="chat_threads"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    title: Mapped[str]=mapped_column(String(200),default="Nimis conversation")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)

class ChatMessage(Base):
    __tablename__="chat_messages"
    id: Mapped[int]=mapped_column(primary_key=True)
    thread_id: Mapped[int]=mapped_column(ForeignKey("chat_threads.id",ondelete="CASCADE"),index=True,nullable=False)
    role: Mapped[str]=mapped_column(String(16),nullable=False)
    content: Mapped[str]=mapped_column(Text,nullable=False)
    card_metadata: Mapped[dict|None]=mapped_column(JSON)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)

class RagDocument(Base):
    __tablename__="rag_documents"
    id: Mapped[int]=mapped_column(primary_key=True)
    filename: Mapped[str]=mapped_column(String(255),nullable=False)
    sha256: Mapped[str]=mapped_column(String(64),unique=True,nullable=False)
    page_count: Mapped[int]=mapped_column(Integer,default=0)
    chunk_count: Mapped[int]=mapped_column(Integer,default=0)
    ingested_by: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=datetime.utcnow)

class RagChunk(Base):
    __tablename__="rag_chunks"
    id: Mapped[int]=mapped_column(primary_key=True)
    document_id: Mapped[int]=mapped_column(ForeignKey("rag_documents.id",ondelete="CASCADE"),index=True)
    page_number: Mapped[int]=mapped_column(Integer,default=0)
    chunk_text: Mapped[str]=mapped_column(Text,nullable=False)
