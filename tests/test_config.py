from voice_receptionist.core.config import Settings

def test_settings_have_safe_development_defaults() -> None:
    settings = Settings(_env_file=None)
    assert settings.env == "development"
    assert settings.ollama_model == "llama3.2:3b"
    assert settings.database_url.startswith("sqlite:///")
