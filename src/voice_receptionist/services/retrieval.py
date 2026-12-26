"""Keyword retrieval baseline; tenant filtering is enforced in SQL."""
import re
from sqlalchemy import select
from sqlalchemy.orm import Session
from voice_receptionist.db.models import Document,DocumentChunk
STOP={"the","and","for","are","you","your","what","when","where","how","does","with","that","this","from","have","has","can","could","would","please"}
def terms(text): return {w for w in re.findall(r"[a-z0-9]{2,}",text.lower()) if w not in STOP}
def retrieve_chunks(db: Session,tenant_id: int,query: str,limit: int=4):
    wanted=terms(query)
    if not wanted: return []
    rows=db.execute(select(DocumentChunk.content,Document.filename).join(Document,Document.id==DocumentChunk.document_id).where(DocumentChunk.tenant_id==tenant_id,Document.tenant_id==tenant_id)).all()
    ranked=[]
    for content,filename in rows:
        score=len(wanted & terms(content))/len(wanted)
        if score: ranked.append((score,{"source":filename,"content":content}))
    ranked.sort(key=lambda x:x[0],reverse=True)
    return [row for _,row in ranked[:limit]]
