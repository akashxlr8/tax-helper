"""
SQLite connection management.
Plain sqlite3 for simplicity. Swap for SQLCipher in production.
"""
from __future__ import annotations
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_connection: sqlite3.Connection | None = None


def get_connection(db_path: str) -> sqlite3.Connection:
    """Return a module-level SQLite connection (single-user app)."""
    global _connection
    if _connection is None:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        _connection = sqlite3.connect(db_path, check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA journal_mode=WAL")
        _connection.execute("PRAGMA foreign_keys=ON")
        logger.info("SQLite connection opened: %s", db_path)
    return _connection


def close_connection() -> None:
    global _connection
    if _connection:
        _connection.close()
        _connection = None
