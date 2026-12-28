-- Nimis Medical Voice Receptionist PostgreSQL schema
-- Execute against a newly created nimis_medical database.
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, full_name VARCHAR(160) NOT NULL, email VARCHAR(320) NOT NULL UNIQUE,
  phone VARCHAR(24) NOT NULL UNIQUE, password_hash VARCHAR(256) NOT NULL,
  role VARCHAR(16) NOT NULL DEFAULT 'patient' CHECK (role IN ('patient','admin')),
  is_active BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);
CREATE INDEX IF NOT EXISTS ix_users_phone ON users(phone);
CREATE INDEX IF NOT EXISTS ix_users_role ON users(role);
CREATE TABLE IF NOT EXISTS departments (
  id SERIAL PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE, description TEXT
);
CREATE TABLE IF NOT EXISTS doctors (
  id SERIAL PRIMARY KEY, department_id INTEGER NOT NULL REFERENCES departments(id),
  full_name VARCHAR(160) NOT NULL, qualification VARCHAR(200) NOT NULL DEFAULT '',
  specialization VARCHAR(160) NOT NULL DEFAULT '', consultation_fee INTEGER NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS ix_doctors_department_id ON doctors(department_id);
CREATE TABLE IF NOT EXISTS appointments (
  id SERIAL PRIMARY KEY, confirmation_code VARCHAR(16) NOT NULL UNIQUE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  patient_name VARCHAR(160) NOT NULL, patient_phone VARCHAR(24) NOT NULL,
  doctor_id INTEGER NOT NULL REFERENCES doctors(id), department_id INTEGER NOT NULL REFERENCES departments(id),
  visit_date DATE NOT NULL, slot_time TIME NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'confirmed' CHECK (status IN ('confirmed','cancelled','completed','pending')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_appointments_user_id ON appointments(user_id);
CREATE INDEX IF NOT EXISTS ix_appointments_patient_phone ON appointments(patient_phone);
CREATE INDEX IF NOT EXISTS ix_appointments_doctor_id ON appointments(doctor_id);
CREATE INDEX IF NOT EXISTS ix_appointments_department_id ON appointments(department_id);
CREATE INDEX IF NOT EXISTS ix_appointment_patient_date ON appointments(user_id,visit_date);
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_doctor_slot ON appointments(doctor_id,visit_date,slot_time) WHERE status <> 'cancelled';
CREATE TABLE IF NOT EXISTS medical_summaries (
  id SERIAL PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  appointment_id INTEGER REFERENCES appointments(id) ON DELETE SET NULL,
  summary_text TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_medical_summaries_patient_id ON medical_summaries(patient_id);
CREATE TABLE IF NOT EXISTS chat_threads (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(200) NOT NULL DEFAULT 'Nimis conversation', created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_chat_threads_user_id ON chat_threads(user_id);
CREATE TABLE IF NOT EXISTS chat_messages (
  id SERIAL PRIMARY KEY, thread_id INTEGER NOT NULL REFERENCES chat_threads(id) ON DELETE CASCADE,
  role VARCHAR(16) NOT NULL, content TEXT NOT NULL, card_metadata JSON,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_chat_messages_thread_id ON chat_messages(thread_id);
CREATE TABLE IF NOT EXISTS rag_documents (
  id SERIAL PRIMARY KEY, filename VARCHAR(255) NOT NULL, sha256 VARCHAR(64) NOT NULL UNIQUE,
  page_count INTEGER NOT NULL DEFAULT 0, chunk_count INTEGER NOT NULL DEFAULT 0,
  ingested_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS rag_chunks (
  id SERIAL PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
  page_number INTEGER NOT NULL DEFAULT 0, chunk_text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_rag_chunks_document_id ON rag_chunks(document_id);
