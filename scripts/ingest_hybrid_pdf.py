"""Admin-only hybrid PDF ingestion: python -m scripts.ingest_hybrid_pdf <pdf> <admin-user-id>."""
import sys
from pathlib import Path
from hashlib import sha256
from sqlalchemy import text
from voice_receptionist.db.session import open_session
from voice_receptionist.guards.authz import require_receptionist_admin
from voice_receptionist.modules.hybrid_rag.ingest import ingest_pdf
from voice_receptionist.modules.hybrid_rag.pgvector_repository import PgVectorRepository
from voice_receptionist.modules.pii_redaction.service import PIIRedactor, LocalSpacyNER
from voice_receptionist.api.app import Embedder


def main():
    if len(sys.argv) != 3: raise SystemExit("Usage: python -m scripts.ingest_hybrid_pdf <pdf-path> <admin-user-id>")
    path = Path(sys.argv[1])
    admin_id = int(sys.argv[2])
    if not path.is_file(): raise SystemExit("PDF file not found.")
    with open_session() as db:
        require_receptionist_admin(db, admin_id)
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    result = ingest_pdf(raw, path.name, Embedder(), PgVectorRepository(open_session),
                        metadata={"ingested_by": admin_id}, redactor=PIIRedactor(LocalSpacyNER()))
    with open_session() as db:
        db.execute(text("""INSERT INTO rag_documents(filename,sha256,page_count,chunk_count,ingested_by)
   VALUES(CAST(:filename AS VARCHAR),CAST(:digest AS VARCHAR),:pages,:chunks,:admin)
   ON CONFLICT(sha256) DO UPDATE SET chunk_count=EXCLUDED.chunk_count"""),
                   {"filename": path.name, "digest": digest, "pages": result["pages"], "chunks": result["chunks"],
                    "admin": admin_id})
        db.commit()
    print(f"Ingested {result['filename']}: {result['chunks']} chunks across {result['pages']} pages.")


if __name__ == "__main__": main()
