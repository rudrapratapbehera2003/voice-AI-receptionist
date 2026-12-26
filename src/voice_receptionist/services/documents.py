"""Tenant-scoped document extraction, chunking, and persistence."""
from io import BytesIO
from sqlalchemy import select,delete
from sqlalchemy.orm import Session
from voice_receptionist.db.models import Document,DocumentChunk
ALLOWED={".txt",".md",".csv",".pdf",".docx"}
def extract_text(filename: str,raw: bytes) -> str:
    suffix="."+filename.rsplit(".",1)[-1].lower() if "." in filename else ""
    if suffix not in ALLOWED: raise ValueError("Supported file types: TXT, Markdown, CSV, PDF, and DOCX.")
    if suffix==".pdf":
        try: from pypdf import PdfReader
        except ImportError as exc: raise ValueError("For PDF files install pypdf: pip install pypdf") from exc
        return "\n".join(p.extract_text() or "" for p in PdfReader(BytesIO(raw)).pages)
    if suffix==".docx":
        try: from docx import Document as WordDocument
        except ImportError as exc: raise ValueError("For DOCX files install python-docx: pip install python-docx") from exc
        return "\n".join(p.text for p in WordDocument(BytesIO(raw)).paragraphs)
    return raw.decode("utf-8-sig",errors="replace")
def split_text(text: str,chunk_size: int=900,overlap: int=120) -> list[str]:
    cleaned=" ".join(text.split())
    if not cleaned: return []
    chunks=[]; start=0
    while start<len(cleaned):
        end=min(start+chunk_size,len(cleaned))
        if end<len(cleaned):
            boundary=cleaned.rfind(" ",start,end)
            if boundary>start+chunk_size//2: end=boundary
        chunks.append(cleaned[start:end].strip())
        if end==len(cleaned): break
        start=max(end-overlap,start+1)
    return [c for c in chunks if c]
def ingest_document(db: Session,tenant_id: int,filename: str,raw: bytes) -> Document:
    chunks=split_text(extract_text(filename,raw))
    if not chunks: raise ValueError("No readable text was found in this file.")
    doc=Document(tenant_id=tenant_id,filename=filename); db.add(doc); db.flush()
    db.add_all([DocumentChunk(tenant_id=tenant_id,document_id=doc.id,chunk_index=i,content=c) for i,c in enumerate(chunks)])
    db.commit(); db.refresh(doc); return doc
def list_documents(db: Session,tenant_id: int): return list(db.scalars(select(Document).where(Document.tenant_id==tenant_id).order_by(Document.created_at.desc())))
def delete_document(db: Session,tenant_id: int,document_id: int) -> bool:
    doc=db.scalar(select(Document).where(Document.id==document_id,Document.tenant_id==tenant_id))
    if doc is None: return False
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id==doc.id,DocumentChunk.tenant_id==tenant_id)); db.delete(doc); db.commit(); return True
