"""Async SQLAlchemy engine from DATABASE_URL: Turso (libsql://, token in TURSO_AUTH_TOKEN) or local SQLite (file:)."""

import os
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import event, pool
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.db.turso import turso_creator

DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///./data/app.db"
TURSO_SCHEMES = ("libsql:", "sqlite+libsql:", "sqlite+aiolibsql:", "https:", "wss:")


class _DbSettings(BaseSettings):
    """Reads DATABASE_URL and TURSO_AUTH_TOKEN from the environment, then .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = ""
    turso_auth_token: str = ""


def is_turso(url: str) -> bool:
    return url.strip().startswith(TURSO_SCHEMES)


def normalize_url(url: str) -> str:
    """Accepts file:./x.db, sqlite:///x.db, sqlite+aiosqlite:///x.db and :memory:; returns an async SQLite URL."""
    raw = url.strip()
    if raw == ":memory:" or raw == "file::memory:":
        return "sqlite+aiosqlite:///:memory:"
    if raw.startswith("file:"):
        return "sqlite+aiosqlite:///" + raw[len("file:") :].split("?")[0]
    if raw.startswith("sqlite+aiosqlite:"):
        return raw
    if raw.startswith("sqlite:"):
        return "sqlite+aiosqlite:" + raw[len("sqlite:") :]
    if is_turso(raw):
        return raw
    scheme = raw.split(":", 1)[0][:20]  # never echo the rest of the URL: it may hold a password
    raise ValueError(f'unsupported database URL scheme "{scheme}": use file:./x.db, sqlite:///x.db or :memory:')


def database_url() -> str:
    return os.environ.get("DATABASE_URL") or _DbSettings().database_url or DEFAULT_DATABASE_URL


def _turso_parts(url: str) -> tuple[str, str | None]:
    """Splits libsql://host?authToken=... into (https-ready url without query, token); token falls back to TURSO_AUTH_TOKEN."""
    from urllib.parse import parse_qs, urlsplit

    for old in ("sqlite+libsql://", "sqlite+aiolibsql://"):
        if url.startswith(old):
            url = "libsql://" + url[len(old) :]
    parts = urlsplit(url)
    token = (parse_qs(parts.query).get("authToken") or [None])[0]
    token = token or os.environ.get("TURSO_AUTH_TOKEN") or _DbSettings().turso_auth_token or None
    return f"{parts.scheme}://{parts.netloc}", token


def _sqlite_file(url: str) -> Path | None:
    prefix = "sqlite+aiosqlite:///"
    path = url[len(prefix) :].split("?")[0] if url.startswith(prefix) else ""
    return None if path in ("", ":memory:") else Path(path)


def create_engine(url: str | None = None, **kwargs: Any) -> AsyncEngine:
    resolved = normalize_url(url if url is not None else database_url())
    if is_turso(resolved):
        remote, token = _turso_parts(resolved)
        return create_async_engine(
            "sqlite+aiosqlite://",
            poolclass=pool.AsyncAdaptedQueuePool,
            pool_size=kwargs.pop("pool_size", 5),
            connect_args={"async_creator_fn": turso_creator(remote, token)},
            **kwargs,
        )
    file = _sqlite_file(resolved)
    if file is not None:
        file.resolve().parent.mkdir(parents=True, exist_ok=True)
    engine = create_async_engine(resolved, **kwargs)

    @event.listens_for(engine.sync_engine, "connect")
    def _foreign_keys(dbapi_connection: Any, _record: Any) -> None:  # SQLite ignores foreign keys unless asked
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine
