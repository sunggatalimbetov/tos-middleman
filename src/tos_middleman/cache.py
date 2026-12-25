from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from pathlib import Path

DEFAULT_DB = Path(
    os.environ.get("TOS_MIDDLEMAN_DB", Path.home() / ".cache" / "tos-middleman" / "audit.sqlite")
)


class RewriteStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_DB
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS rewrites ("
            "url TEXT NOT NULL, "
            "source_hash TEXT NOT NULL, "
            "original TEXT NOT NULL, "
            "rewritten TEXT NOT NULL, "
            "model TEXT NOT NULL, "
            "created_at REAL NOT NULL, "
            "PRIMARY KEY (url, source_hash))"
        )
        self._conn.commit()

    def get(self, url: str, original: str) -> str | None:
        source_hash = hashlib.sha256(original.encode("utf-8")).hexdigest()
        row = self._conn.execute(
            "SELECT rewritten FROM rewrites WHERE url = ? AND source_hash = ?",
            (url, source_hash),
        ).fetchone()
        return row[0] if row else None

    def put(self, url: str, original: str, rewritten: str, model: str) -> None:
        source_hash = hashlib.sha256(original.encode("utf-8")).hexdigest()
        self._conn.execute(
            "INSERT OR REPLACE INTO rewrites (url, source_hash, original, rewritten, model, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (url, source_hash, original, rewritten, model, time.time()),
        )
        self._conn.commit()
