-- Base Nimis receptionist schema. Apply sql/20270101_receptionist_refactor.sql afterwards.
CREATE TABLE IF NOT EXISTS users(id SERIAL PRIMARY KEY,full_name VARCHAR(160) NOT NULL,email VARCHAR(320) NOT NULL UNIQUE,
 phone VARCHAR(24) NOT NULL UNIQUE,password_hash VARCHAR(256) NOT NULL,role VARCHAR(16) NOT NULL DEFAULT 'patient'
 CHECK(role IN('patient','admin')),is_active BOOLEAN NOT NULL DEFAULT TRUE,created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS departments(id SERIAL PRIMARY KEY,name VARCHAR(100) NOT NULL UNIQUE,description TEXT);
CREATE TABLE IF NOT EXISTS doctors(id SERIAL PRIMARY KEY,department_id INTEGER NOT NULL REFERENCES departments(id),
 full_name VARCHAR(160) NOT NULL,qualification VARCHAR(200) NOT NULL DEFAULT '',specialization VARCHAR(160) NOT NULL DEFAULT '',
 consultation_fee NUMERIC(10,2) NOT NULL DEFAULT 0,is_active BOOLEAN NOT NULL DEFAULT TRUE);
CREATE TABLE IF NOT EXISTS appointments(id SERIAL PRIMARY KEY,confirmation_code VARCHAR(16) NOT NULL UNIQUE,
 user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,patient_name VARCHAR(160) NOT NULL,patient_phone VARCHAR(24) NOT NULL,
 doctor_id INTEGER NOT NULL REFERENCES doctors(id),department_id INTEGER NOT NULL REFERENCES departments(id),
 visit_date DATE NOT NULL,slot_time TIME NOT NULL,duration_minutes INTEGER NOT NULL DEFAULT 30,
 status VARCHAR(20) NOT NULL DEFAULT 'confirmed' CHECK(status IN('confirmed','cancelled','completed','pending')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS ix_appointments_user_id ON appointments(user_id);
CREATE INDEX IF NOT EXISTS ix_appointments_doctor_id ON appointments(doctor_id);
CREATE INDEX IF NOT EXISTS ix_appointment_patient_date ON appointments(user_id,visit_date);
CREATE TABLE IF NOT EXISTS medical_summaries(id SERIAL PRIMARY KEY,patient_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 appointment_id INTEGER REFERENCES appointments(id) ON DELETE SET NULL,summary_text TEXT NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS rag_documents(id SERIAL PRIMARY KEY,filename VARCHAR(255) NOT NULL,sha256 VARCHAR(64) NOT NULL UNIQUE,
 page_count INTEGER NOT NULL DEFAULT 0,chunk_count INTEGER NOT NULL DEFAULT 0,
 ingested_by INTEGER REFERENCES users(id) ON DELETE SET NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS rag_chunks(id SERIAL PRIMARY KEY,document_id INTEGER REFERENCES rag_documents(id) ON DELETE CASCADE,
 page_number INTEGER NOT NULL DEFAULT 0,chunk_text TEXT NOT NULL);
