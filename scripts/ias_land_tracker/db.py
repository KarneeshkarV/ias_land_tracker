"""SQLite readers for the officer tables. Returns plain list[dict]."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def read_officers(db_path: Path | str, table: str) -> list[dict]:
    db_path = Path(db_path)
    if not db_path.exists():
        return []
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        try:
            cur = conn.execute(f"SELECT * FROM {table}")
        except sqlite3.OperationalError:
            return []
        return [dict(row) for row in cur.fetchall()]
