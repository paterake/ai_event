import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator


def _connect(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def _cursor(db_path: str) -> Generator[sqlite3.Cursor, None, None]:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    finally:
        conn.close()


def init(db_path: str) -> None:
    with _cursor(db_path) as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS responses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at  TEXT NOT NULL,
                updated_at  TEXT,
                email       TEXT,
                data        TEXT NOT NULL
            )
        """)
        # Migration: add updated_at to any existing database that pre-dates this column.
        try:
            cur.execute("ALTER TABLE responses ADD COLUMN updated_at TEXT")
        except sqlite3.OperationalError:
            pass
        # Migration: add email column for a concurrency-safe upsert keyed by email.
        try:
            cur.execute("ALTER TABLE responses ADD COLUMN email TEXT")
        except sqlite3.OperationalError:
            pass

        cur.execute("""
            UPDATE responses
            SET email = NULLIF(TRIM(json_extract(data, '$.email')), '')
            WHERE email IS NULL
        """)
        cur.execute("""
            DELETE FROM responses
            WHERE email IS NOT NULL
              AND id NOT IN (
                SELECT MAX(id)
                FROM responses
                WHERE email IS NOT NULL
                GROUP BY email
              )
        """)
        try:
            cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS responses_email_unique ON responses(email)")
        except sqlite3.IntegrityError:
            pass


def upsert_response(db_path: str, data: dict[str, Any], email_key: str = "email") -> tuple[int, bool]:
    """Insert or update a response. Returns (id, was_updated).

    If a non-blank email matches an existing row, that row is updated.
    Otherwise a new row is inserted.
    """
    email = (data.get(email_key) or "").strip()
    now = datetime.now(timezone.utc).isoformat()

    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        data_json = json.dumps(data)

        if email:
            try:
                cur.execute(
                    "INSERT INTO responses (created_at, updated_at, email, data) VALUES (?, NULL, ?, ?)",
                    (now, email, data_json),
                )
                conn.commit()
                return cur.lastrowid, False  # type: ignore[return-value]
            except sqlite3.IntegrityError:
                cur.execute(
                    "UPDATE responses SET data = ?, updated_at = ? WHERE email = ?",
                    (data_json, now, email),
                )
                conn.commit()
                row = cur.execute("SELECT id FROM responses WHERE email = ?", (email,)).fetchone()
                return int(row["id"]), True

        cur.execute(
            "INSERT INTO responses (created_at, updated_at, email, data) VALUES (?, NULL, NULL, ?)",
            (now, data_json),
        )
        conn.commit()
        return cur.lastrowid, False  # type: ignore[return-value]
    finally:
        conn.close()


def get_all(db_path: str) -> list[dict[str, Any]]:
    with _cursor(db_path) as cur:
        rows = cur.execute(
            "SELECT id, created_at, updated_at, data FROM responses ORDER BY created_at DESC"
        ).fetchall()
    return [
        {
            "id": r["id"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
            **json.loads(r["data"]),
        }
        for r in rows
    ]


def get_summary(db_path: str, attending_key: str = "attending") -> dict[str, int]:
    rows = get_all(db_path)
    summary: dict[str, int] = {}
    for row in rows:
        val = row.get(attending_key, "Unknown")
        summary[val] = summary.get(val, 0) + 1
    return summary
