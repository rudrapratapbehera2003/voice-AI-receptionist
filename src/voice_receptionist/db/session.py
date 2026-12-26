"""Database engine and unit-of-work session factory."""
from functools import lru_cache
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from voice_receptionist.core.config import get_settings
from voice_receptionist.db.base import Base
@lru_cache(maxsize=1)
def get_engine():
    url=get_settings().database_url
    if url.startswith("sqlite:///") and ":memory:" not in url:
        path=url.removeprefix("sqlite:///").split("?")[0]
        if path and path != ":memory:": Path(path).parent.mkdir(parents=True,exist_ok=True)
    return create_engine(url,future=True,pool_pre_ping=True,connect_args={"check_same_thread":False} if url.startswith("sqlite") else {})
@lru_cache(maxsize=1)
def get_session_factory(): return sessionmaker(bind=get_engine(),autoflush=False,expire_on_commit=False,class_=Session)
def init_db():
    from voice_receptionist.db import models  # noqa
    Base.metadata.create_all(bind=get_engine())
def open_session(): return get_session_factory()()
