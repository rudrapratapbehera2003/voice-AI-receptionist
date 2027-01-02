from pathlib import Path


def test_streamlit_entrypoint_is_valid_python():
    path = Path(__file__).resolve().parents[1] / "src" / "voice_receptionist" / "ui" / "streamlit_app.py"
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
