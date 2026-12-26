from __future__ import annotations

import hashlib
import json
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
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS llm_cache ("
            "kind TEXT NOT NULL, "
            "key TEXT NOT NULL, "
            "payload TEXT NOT NULL, "
            "model TEXT NOT NULL, "
            "created_at REAL NOT NULL, "
            "PRIMARY KEY (kind, key))"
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

    def cache_get(self, kind: str, key: str) -> object | None:
        row = self._conn.execute(
            "SELECT payload FROM llm_cache WHERE kind = ? AND key = ?",
            (kind, key),
        ).fetchone()
        if row is None:
            return None
        try:
            return json.loads(row[0])
        except ValueError:
            return None

    def cache_put(self, kind: str, key: str, payload: object, model: str = "") -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO llm_cache (kind, key, payload, model, created_at) VALUES (?, ?, ?, ?, ?)",
            (kind, key, json.dumps(payload, ensure_ascii=False), model, time.time()),
        )
        self._conn.commit()
