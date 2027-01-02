from voice_receptionist.core.config import Settings, resolve_database_url


def test_nimis_settings_use_small_local_model():
    settings = Settings(_env_file=None)
    assert settings.ollama_model == "llama3.2:1b"
    assert settings.timezone == "Asia/Kolkata"


def test_database_url_uses_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/nimis_medical")
    assert resolve_database_url().startswith("postgresql+psycopg://")
