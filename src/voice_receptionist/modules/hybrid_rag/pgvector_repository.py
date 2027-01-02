"""PostgreSQL pgvector repository. Embeddings are supplied by the configured embedder."""
import json
from sqlalchemy import text


class PgVectorRepository:
    def __init__(self, db_factory): self.db_factory = db_factory

    def upsert(self, records):
        with self.db_factory() as db:
            for row in records:
                vector = "[" + ",".join(str(float(x)) for x in row["vector"]) + "]"
                db.execute(text("""INSERT INTO rag_chunks(chunk_key,chunk_text,page_number,metadata,embedding)
     VALUES(:key,:body,:page,CAST(:meta AS JSONB),CAST(:vec AS vector))
     ON CONFLICT(chunk_key) DO UPDATE SET chunk_text=EXCLUDED.chunk_text,metadata=EXCLUDED.metadata,embedding=EXCLUDED.embedding"""),
                           {"key": row["id"], "body": row["text"], "page": row["metadata"]["page"],
                            "meta": json.dumps(row["metadata"]), "vec": vector})
            db.commit()

    def filtered_chunks(self, filters):
        with self.db_factory() as db:
            rows = db.execute(text("""SELECT chunk_key AS id,chunk_text AS text,metadata FROM rag_chunks
    WHERE (CAST(:filename AS VARCHAR) IS NULL OR metadata->>'filename'=CAST(:filename AS VARCHAR))
    AND (CAST(:department AS VARCHAR) IS NULL OR metadata->>'department'=CAST(:department AS VARCHAR))"""),
                              {"filename": filters.get("filename"), "department": filters.get("department")}).mappings()
            return [{"id": r["id"], "text": r["text"], "metadata": r["metadata"]} for r in rows]

    def dense_search(self, vector, filters, k):
        literal = "[" + ",".join(str(float(x)) for x in vector) + "]"
        with self.db_factory() as db:
            rows = db.execute(text("""SELECT chunk_key AS id,chunk_text AS text,metadata,
    1-(embedding <=> CAST(:vec AS vector)) AS score FROM rag_chunks
    WHERE embedding IS NOT NULL AND (CAST(:filename AS VARCHAR) IS NULL OR metadata->>'filename'=CAST(:filename AS VARCHAR))
    AND (CAST(:department AS VARCHAR) IS NULL OR metadata->>'department'=CAST(:department AS VARCHAR))
    ORDER BY embedding <=> CAST(:vec AS vector) LIMIT :limit"""),
                              {"vec": literal, "filename": filters.get("filename"),
                               "department": filters.get("department"), "limit": k}).mappings()
            return [dict(x) for x in rows]
