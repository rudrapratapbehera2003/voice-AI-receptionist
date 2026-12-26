"""Optional local Whisper transcription and gTTS speech synthesis."""
from io import BytesIO
from pathlib import Path
import tempfile
def transcribe_audio(audio_bytes: bytes) -> str:
    try: from faster_whisper import WhisperModel
    except ImportError as exc: raise RuntimeError("Install optional transcription: pip install faster-whisper") from exc
    path=None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as f: f.write(audio_bytes); path=Path(f.name)
        model=WhisperModel("tiny",device="cpu",compute_type="int8")
        segments,_=model.transcribe(str(path),vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()
    finally:
        if path: path.unlink(missing_ok=True)
def synthesize_speech(text: str) -> bytes:
    try: from gtts import gTTS
    except ImportError as exc: raise RuntimeError("Install optional TTS: pip install gTTS") from exc
    output=BytesIO(); gTTS(text=text,lang="en").write_to_fp(output); return output.getvalue()
