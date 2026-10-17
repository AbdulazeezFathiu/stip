from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

# Every Stip table lives in the Postgres schema "stip", next to the other products' schemas in the
# shared database. SQLite has no schemas, so there the name is mapped away (schema_translate_map).
SCHEMA = "stip"


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


_engine: Engine | None = None
_factory: sessionmaker[Session] | None = None


def _normalise(url: str) -> str:
    # Railway and Render hand out postgres:// URLs; SQLAlchemy wants a driver name.
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def get_engine() -> Engine:
    global _engine, _factory
    if _engine is None:
        url = _normalise(get_settings().database_url)
        kwargs: dict = {"pool_pre_ping": True}
        if url.startswith("sqlite"):
            kwargs["connect_args"] = {"check_same_thread": False}
            kwargs["execution_options"] = {"schema_translate_map": {SCHEMA: None}}
        _engine = create_engine(url, **kwargs)
        if url.startswith("sqlite"):

            @event.listens_for(_engine, "connect")
            def _fk(dbapi_conn, _):  # pragma: no cover - trivial
                dbapi_conn.execute("PRAGMA foreign_keys=ON")

        _factory = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def is_sqlite(engine: Engine | None = None) -> bool:
    return (engine or get_engine()).dialect.name == "sqlite"


def create_schema(engine: Engine | None = None) -> None:
    """CREATE SCHEMA stip on Postgres (Alembic's env.py also does this). No-op on SQLite."""
    engine = engine or get_engine()
    if not is_sqlite(engine):
        with engine.begin() as conn:
            conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))


def reset_engine() -> None:
    """Used by tests to point at a fresh database."""
    global _engine, _factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _factory = None


def SessionLocal() -> Session:
    get_engine()
    assert _factory is not None
    return _factory()


@contextmanager
def session_scope() -> Iterator[Session]:
    s = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def get_db() -> Iterator[Session]:
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()
