from voice_receptionist.services.pdf_ingestion import split_chunks

def test_pdf_chunking_preserves_final_content():
    value=" ".join(f"word{i}" for i in range(500))
    chunks=split_chunks(value,250,40)
    assert len(chunks)>1 and "word499" in chunks[-1]
