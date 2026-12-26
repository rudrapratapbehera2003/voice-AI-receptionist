from voice_receptionist.services.documents import split_text
def test_chunking_preserves_final_content():
    text=" ".join(f"word{i}" for i in range(500)); chunks=split_text(text,250,40)
    assert len(chunks)>1 and "word499" in chunks[-1]
