"""Speech synthesis adapter. STT lives in modules/transcription."""
from io import BytesIO
import re


def clean_for_tts(value: str) -> str:
    value = re.sub(r"\x60{3}.*?\x60{3}", " ", value, flags=re.S)
    value = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", value)
    value = re.sub(r"[*_~#>\x60|]", " ", value)
    value = re.sub(r"[^\w\s.,!?;()-]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def synthesize_speech(value: str) -> bytes:
    try:
        from gtts import gTTS
    except ImportError as exc:
        raise RuntimeError("Install voice extras: pip install -e .[voice]") from exc
    output = BytesIO()
    gTTS(text=clean_for_tts(value), lang="en").write_to_fp(output)
    return output.getvalue()
