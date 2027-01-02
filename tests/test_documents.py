from voice_receptionist.modules.hybrid_rag.ingest import chunk_text


def test_hybrid_chunking_preserves_final_content():
    value = " ".join(f"word{i}" for i in range(500))
    chunks = chunk_text(value, 250, 40)
    assert len(chunks) > 1 and "word499" in chunks[-1]
