"""PostgreSQL-first SQLAlchemy engine/session management."""
from functools import lru_cache
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from voice_receptionist.core.config import resolve_database_url
from voice_receptionist.db.base import Base


@lru_cache(maxsize=1)
def get_engine():
    return create_engine(resolve_database_url(), pool_pre_ping=True, future=True)


@lru_cache(maxsize=1)
def get_session_factory():
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False, class_=Session)


def open_session():
    return get_session_factory()()


def init_db():
    from voice_receptionist.db import models  # noqa
    Base.metadata.create_all(get_engine())
