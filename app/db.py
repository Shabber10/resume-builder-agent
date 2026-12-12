"""Database store for generated resumes (Supabase Postgres with SQLite fallback)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import settings

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class _PgCursor:
    def __init__(self, cur: Any, lastrowid: int = 0) -> None:
        self._cur = cur
        self.lastrowid = lastrowid

    def fetchone(self) -> Any:
        return self._cur.fetchone()

    def fetchall(self) -> list[Any]:
        return self._cur.fetchall()


class _PgConn:
    def __init__(self, conn: Any) -> None:
        self._conn = conn

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> _PgCursor:
        pg_sql = sql.replace("?", "%s")
        is_insert = pg_sql.lstrip().upper().startswith("INSERT")
        if is_insert and "RETURNING" not in pg_sql.upper() and "ON CONFLICT" not in pg_sql.upper():
            pg_sql = f"{pg_sql.rstrip().rstrip(';')} RETURNING id"
            cur = self._conn.execute(pg_sql, params)
            row = cur.fetchone()
            return _PgCursor(cur, lastrowid=int(row["id"]) if row and "id" in row else 0)
        return _PgCursor(self._conn.execute(pg_sql, params))

    def executescript(self, script: str) -> None:
        for stmt in script.split(";"):
            s = stmt.strip()
            if s:
                self._conn.execute(s)

    def commit(self) -> None:
        self._conn.commit()


class ResumeDatabase:
    def __init__(self, db_path: Path | None = None) -> None:
        self.use_postgres = bool(settings.database_url and db_path is None and psycopg is not None)
        self.db_path = db_path or (settings.data_dir / "resume_agent.db")
        if not self.use_postgres:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[Any]:
        if self.use_postgres:
            raw = psycopg.connect(settings.database_url, row_factory=dict_row, prepare_threshold=None)
            conn = _PgConn(raw)
            try:
                yield conn
                conn.commit()
            finally:
                raw.close()
        else:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def init_schema(self) -> None:
        pk = "SERIAL PRIMARY KEY" if self.use_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        with self.connect() as conn:
            conn.executescript(
                f"""
                CREATE TABLE IF NOT EXISTS resume_history (
                    id {pk},
                    candidate_name TEXT NOT NULL,
                    target_role TEXT NOT NULL,
                    pdf_filename TEXT NOT NULL,
                    objective TEXT NOT NULL DEFAULT '',
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def save_resume_record(
        self, candidate_name: str, target_role: str, pdf_filename: str, objective: str, payload: dict[str, Any]
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO resume_history (candidate_name, target_role, pdf_filename, objective, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (candidate_name, target_role, pdf_filename, objective, json.dumps(payload), _utc_now()),
            )
            return int(cur.lastrowid)

    def list_history(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, candidate_name, target_role, pdf_filename, objective, created_at FROM resume_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
