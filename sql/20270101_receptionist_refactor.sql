-- Install pgvector and btree_gist on the PostgreSQL server before running.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE appointments ADD COLUMN IF NOT EXISTS duration_minutes INTEGER NOT NULL DEFAULT 30;
ALTER TABLE doctors ALTER COLUMN consultation_fee TYPE NUMERIC(10,2) USING consultation_fee::NUMERIC(10,2);
ALTER TABLE rag_chunks ALTER COLUMN document_id DROP NOT NULL;
ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS chunk_key VARCHAR(64);
ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS embedding vector(384);
CREATE UNIQUE INDEX IF NOT EXISTS uq_rag_chunks_chunk_key ON rag_chunks(chunk_key);
CREATE INDEX IF NOT EXISTS ix_rag_chunks_metadata ON rag_chunks USING GIN(metadata);
CREATE INDEX IF NOT EXISTS ix_rag_chunks_embedding ON rag_chunks USING hnsw(embedding vector_cosine_ops);
DROP TABLE IF EXISTS chat_messages;
DROP TABLE IF EXISTS chat_threads;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_constraint WHERE conname='ex_appointment_doctor_overlap') THEN
  ALTER TABLE appointments ADD CONSTRAINT ex_appointment_doctor_overlap EXCLUDE USING gist
   (doctor_id WITH =,tsrange(visit_date+slot_time,visit_date+slot_time+make_interval(mins=>duration_minutes),'[)') WITH &&)
   WHERE(status IN ('pending','confirmed'));
 END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_constraint WHERE conname='ex_appointment_patient_overlap') THEN
  ALTER TABLE appointments ADD CONSTRAINT ex_appointment_patient_overlap EXCLUDE USING gist
   (user_id WITH =,tsrange(visit_date+slot_time,visit_date+slot_time+make_interval(mins=>duration_minutes),'[)') WITH &&)
   WHERE(user_id IS NOT NULL AND status IN ('pending','confirmed'));
 END IF;
END $$;
