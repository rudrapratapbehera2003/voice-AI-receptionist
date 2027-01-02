from hashlib import sha256
from io import BytesIO
from pypdf import PdfReader


def chunk_text(text, size=900, overlap=120):
    words = " ".join(text.split()).split()
    out = []
    start = 0
    while start < len(words):
        end = start
        count = 0
        while end < len(words):
            width = len(words[end]) + (1 if end > start else 0)
            if end > start and count + width > size: break
            count += width
            end += 1
        if end == start: end += 1
        out.append(" ".join(words[start:end]))
        if end >= len(words): break
        next_pos = end
        chars = 0
        while next_pos > start and chars < overlap:
            next_pos -= 1
            chars += len(words[next_pos]) + 1
        start = max(start + 1, next_pos)
    return out


def ingest_pdf(raw: bytes, filename: str, embed, repository, metadata=None, redactor=None):
    if not raw or len(raw) > 20 * 1024 * 1024: raise ValueError("PDF must be between 1 byte and 20 MB.")
    reader = PdfReader(BytesIO(raw))
    if reader.is_encrypted: raise ValueError("Encrypted PDF is not supported.")
    records = []
    for page_no, page in enumerate(reader.pages, 1):
        for index, chunk in enumerate(chunk_text(page.extract_text() or "")):
            clean = redactor.redact(chunk).text if redactor else chunk
            records.append({"id": sha256(f"{filename}:{page_no}:{index}:{clean}".encode()).hexdigest(),
                            "text": clean, "vector": embed(clean),
                            "metadata": {"filename": filename, "page": page_no, **(metadata or {})}})
    if not records: raise ValueError("No extractable text found; OCR scanned documents before ingestion.")
    repository.upsert(records)
    return {"filename": filename, "pages": len(reader.pages), "chunks": len(records)}
