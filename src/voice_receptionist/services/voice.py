"""Optional local faster-whisper STT and gTTS synthesis."""
from io import BytesIO
from pathlib import Path
from functools import lru_cache
import re,tempfile
from voice_receptionist.core.config import get_settings
@lru_cache(maxsize=1)
def _whisper_model():
    from faster_whisper import WhisperModel
    return WhisperModel(get_settings().whisper_model,device="cpu",compute_type="int8")
def transcribe_audio(audio_bytes:bytes)->str:
    try: model=_whisper_model()
    except ImportError as exc: raise RuntimeError("Install optional voice dependencies: pip install -e .[voice]") from exc
    path=None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as f: f.write(audio_bytes); path=Path(f.name)
        segments,_=model.transcribe(str(path),vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()
    finally:
        if path: path.unlink(missing_ok=True)
def clean_for_tts(value:str)->str:
    value=re.sub(r"\x60{3}.*?\x60{3}"," ",value,flags=re.S)
    value=re.sub(r"!?\[[^\]]*\]\([^)]*\)"," ",value)
    value=re.sub(r"[*_~#>\x60|]"," ",value)
    value=re.sub(r"[^\w\s.,!?;()-]"," ",value)
    return re.sub(r"\s+"," ",value).strip()
def synthesize_speech(value:str)->bytes:
    try: from gtts import gTTS
    except ImportError as exc: raise RuntimeError("Install optional voice dependencies: pip install -e .[voice]") from exc
    output=BytesIO(); gTTS(text=clean_for_tts(value),lang="en").write_to_fp(output); return output.getvalue()
