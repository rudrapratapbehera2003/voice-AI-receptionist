"""Environment-backed application settings."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Typed configuration; credentials belong in environment variables."""
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", env_file_encoding="utf-8", extra="ignore")
    name: str = "Voice AI Receptionist"
    env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./data/voice_receptionist.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one cached settings instance per process."""
    return Settings()
