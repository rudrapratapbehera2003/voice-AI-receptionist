"""Admin-guarded PDF ingestion for approved hospital FAQ/policy material."""
from hashlib import sha256
from io import BytesIO
from sqlalchemy import select
from sqlalchemy.orm import Session
from pypdf import PdfReader
from voice_receptionist.db.models import RagDocument,RagChunk
from voice_receptionist.services.auth import is_admin
def split_chunks(value,size=1000,overlap=120):
    words=" ".join(value.split()).split()
    result=[]; start=0
    while start<len(words):
        end=start; char_count=0
        while end<len(words):
            extra=len(words[end])+(1 if end>start else 0)
            if end>start and char_count+extra>size: break
            char_count+=extra; end+=1
        if end==start: end+=1
        result.append(" ".join(words[start:end]))
        if end>=len(words): break
        next_start=end; overlap_chars=0
        while next_start>start and overlap_chars<overlap:
            next_start-=1
            overlap_chars+=len(words[next_start])+1
        start=max(start+1,next_start)
    return [x for x in result if x.strip()]
def ingest_pdf_bytes_admin(db:Session,user_id:int,filename:str,raw:bytes):
    if not is_admin(db,user_id): raise PermissionError("Current PostgreSQL admin role is required for PDF upload.")
    if not filename.lower().endswith(".pdf"): raise ValueError("Only PDF files are accepted.")
    if not raw or len(raw)>20*1024*1024: raise ValueError("PDF must be non-empty and no larger than 20 MB.")
    digest=sha256(raw).hexdigest()
    existing=db.scalar(select(RagDocument).where(RagDocument.sha256==digest))
    if existing: return existing
    reader=PdfReader(BytesIO(raw))
    if reader.is_encrypted: raise ValueError("Encrypted PDFs are not supported.")
    chunks=[(page_no,chunk) for page_no,page in enumerate(reader.pages,1)
            for chunk in split_chunks(page.extract_text() or "")]
    if not chunks: raise ValueError("No extractable text found. OCR scanned PDFs before ingestion.")
    doc=RagDocument(filename=filename,sha256=digest,page_count=len(reader.pages),
                    chunk_count=len(chunks),ingested_by=user_id)
    db.add(doc); db.flush()
    db.add_all([RagChunk(document_id=doc.id,page_number=page_no,chunk_text=chunk)
                for page_no,chunk in chunks])
    db.commit(); db.refresh(doc)
    return doc
