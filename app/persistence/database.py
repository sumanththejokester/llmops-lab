from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, settings


class DatabaseUnavailable(RuntimeError):
    """Required configured storage could not be reached."""


class Database:
    """One process-wide engine with short-lived sessions per operation."""

    def __init__(self, config: Settings = settings):
        self.config = config
        kwargs = {
            "pool_pre_ping": config.database_pool_pre_ping,
            "pool_size": config.database_pool_size,
            "max_overflow": config.database_max_overflow,
        }
        if config.database_url.startswith("sqlite"):
            kwargs.pop("pool_size")
            kwargs.pop("max_overflow")
            kwargs["connect_args"] = {"check_same_thread": False}
        else:
            kwargs["connect_args"] = {"connect_timeout": config.database_connect_timeout}
        try:
            self.engine: Engine = create_engine(config.database_url, **kwargs)
        except SQLAlchemyError as exc:
            raise DatabaseUnavailable("Unable to configure database engine.") from exc
        self.sessions = sessionmaker(self.engine, expire_on_commit=False, class_=Session)

    @contextmanager
    def session(self) -> Iterator[Session]:
        session = self.sessions()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def check(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError as exc:
            raise DatabaseUnavailable("Configured database is unavailable.") from exc

    def close(self) -> None:
        self.engine.dispose()
