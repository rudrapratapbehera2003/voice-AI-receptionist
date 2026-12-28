"""Small PDF text extraction helper; database ingestion lives in pdf_ingestion.py."""
from io import BytesIO
from pypdf import PdfReader

def extract_pdf_text(raw:bytes)->list[tuple[int,str]]:
    reader=PdfReader(BytesIO(raw))
    if reader.is_encrypted: raise ValueError("Encrypted PDFs are not supported.")
    return [(i,page.extract_text() or "") for i,page in enumerate(reader.pages,1)]
