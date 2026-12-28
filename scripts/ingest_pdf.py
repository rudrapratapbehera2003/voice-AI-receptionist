"""CLI ingestion for approved hospital policy/FAQ PDFs only."""
import argparse,hashlib
from pathlib import Path
from pypdf import PdfReader
from sqlalchemy import text
from voice_receptionist.db.session import init_db,open_session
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
def ingest(path:Path):
    raw=path.read_bytes()
    if len(raw)>20*1024*1024: raise ValueError("PDF exceeds the 20 MB limit.")
    digest=hashlib.sha256(raw).hexdigest(); reader=PdfReader(str(path))
    if reader.is_encrypted: raise ValueError("Encrypted PDFs are not supported.")
    chunks=[(n,c) for n,p in enumerate(reader.pages,1) for c in split_chunks(p.extract_text() or "")]
    if not chunks: raise ValueError("No extractable text. OCR scanned PDFs before ingestion.")
    init_db()
    with open_session() as db:
        if db.execute(text("SELECT id FROM rag_documents WHERE sha256=:h"),{"h":digest}).scalar():
            print("Already ingested:",path.name); return
        doc=db.execute(text("""INSERT INTO rag_documents(filename,sha256,page_count,chunk_count,created_at)
        VALUES(:f,:h,:p,:c,CURRENT_TIMESTAMP) RETURNING id"""),{"f":path.name,"h":digest,"p":len(reader.pages),"c":len(chunks)}).scalar_one()
        db.execute(text("INSERT INTO rag_chunks(document_id,page_number,chunk_text) VALUES(:d,:p,:t)"),
                   [{"d":doc,"p":p,"t":c} for p,c in chunks]); db.commit()
    print(f"Ingested {path.name}: {len(reader.pages)} pages, {len(chunks)} chunks.")
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("pdf",type=Path); ingest(parser.parse_args().pdf)
