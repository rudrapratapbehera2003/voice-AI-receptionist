from pathlib import Path


def test_refactor_modules_compile():
    root = Path(__file__).resolve().parents[1] / "src" / "voice_receptionist"
    files = list((root / "modules").rglob("*.py")) + list((root / "api").rglob("*.py")) + list(
        (root / "repositories").rglob("*.py")) + list((root / "contracts").rglob("*.py")) + list(
        (root / "guards").rglob("*.py"))
    for path in files: compile(path.read_text(encoding="utf-8"), str(path), "exec")
