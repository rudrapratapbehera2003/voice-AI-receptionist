"""Configuration from environment and local .env."""
import os
from functools import lru_cache
from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict


def _env(name, default=None):
    if name in os.environ: return os.environ[name]
    try:
        from dotenv import dotenv_values
        return dotenv_values(".env").get(name, default)
    except ImportError:
        return default


def resolve_database_url():
    direct = _env("DATABASE_URL")
    if direct: return direct.replace("postgres://", "postgresql+psycopg://", 1) if direct.startswith(
        "postgres://") else direct
    host = _env("PGHOST")
    if host:
        user = quote_plus(_env("PGUSER", "postgres"))
        password = quote_plus(_env("PGPASSWORD", ""))
        return f"postgresql+psycopg://{user}:{password}@{host}:{_env('PGPORT', '5432')}/{_env('PGDATABASE', 'nimis_medical')}"
    return "postgresql+psycopg://postgres:postgres@localhost:5432/nimis_medical"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    name: str = "Nimis Medical Voice Receptionist"
    env: str = "development"
    log_level: str = "INFO"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    ollama_embedding_model: str = "all-minilm"
    whisper_model: str = "tiny"
    timezone: str = "Asia/Kolkata"
    ws_ticket_secret: str = ""
    nimis_api_base_url: str = "http://localhost:8000"


@lru_cache(maxsize=1)
def get_settings(): return Settings()
