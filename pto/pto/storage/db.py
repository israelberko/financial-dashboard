"""
SQLite-backed local cache for offline support and sync state tracking.
Tasks written here before being pushed to Jira / Google Tasks,
and updated once the remote op succeeds.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from pto.models import Destination, Priority, Task, TaskStatus

DB_PATH = Path.home() / ".pto" / "tasks.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db() -> None:
    """Create tables if they don't exist."""
    with _conn() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT '',
                destination TEXT    NOT NULL DEFAULT 'Uncertain',
                due_date    TEXT,
                priority    TEXT    NOT NULL DEFAULT 'Medium',
                needs_clarification INTEGER NOT NULL DEFAULT 0,
                clarification_query TEXT    NOT NULL DEFAULT '',
                status      TEXT    NOT NULL DEFAULT 'pending',
                remote_id   TEXT,
                remote_url  TEXT,
                raw_input   TEXT    NOT NULL DEFAULT '',
                created_at  TEXT    NOT NULL,
                updated_at  TEXT    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sync_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id     INTEGER NOT NULL,
                action      TEXT    NOT NULL,
                result      TEXT    NOT NULL,
                detail      TEXT,
                ts          TEXT    NOT NULL
            );
            """
        )


def save_task(task: Task) -> int:
    """Insert a new task and return its row id."""
    now = _utc_now()
    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO tasks
              (title, description, destination, due_date, priority,
               needs_clarification, clarification_query,
               status, remote_id, remote_url, raw_input, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                task.title,
                task.description,
                task.destination.value,
                task.due_date,
                task.priority.value,
                int(task.needs_clarification),
                task.clarification_query,
                task.status.value,
                task.remote_id,
                task.remote_url,
                task.raw_input,
                now,
                now,
            ),
        )
        return cur.lastrowid


def update_task(task: Task) -> None:
    """Persist changes to an existing task row."""
    with _conn() as con:
        con.execute(
            """
            UPDATE tasks SET
              title=?, description=?, destination=?, due_date=?, priority=?,
              needs_clarification=?, clarification_query=?,
              status=?, remote_id=?, remote_url=?, updated_at=?
            WHERE id=?
            """,
            (
                task.title,
                task.description,
                task.destination.value,
                task.due_date,
                task.priority.value,
                int(task.needs_clarification),
                task.clarification_query,
                task.status.value,
                task.remote_id,
                task.remote_url,
                _utc_now(),
                task.id,
            ),
        )


def get_all_tasks(limit: int = 200) -> list[Task]:
    """Return tasks ordered by creation date descending."""
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_row_to_task(r) for r in rows]


def get_pending_tasks() -> list[Task]:
    """Tasks that haven't been synced yet (offline queue)."""
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM tasks WHERE status='pending' ORDER BY created_at"
        ).fetchall()
    return [_row_to_task(r) for r in rows]


def get_task(task_id: int) -> Optional[Task]:
    with _conn() as con:
        row = con.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return _row_to_task(row) if row else None


def log_sync(task_id: int, action: str, result: str, detail: str = "") -> None:
    with _conn() as con:
        con.execute(
            "INSERT INTO sync_log (task_id, action, result, detail, ts) VALUES (?,?,?,?,?)",
            (task_id, action, result, detail, _utc_now()),
        )


def find_recent_duplicates(title: str, destination: str, hours: int = 24) -> list[Task]:
    """Check if a similar task was created in the last N hours (duplicate guard)."""
    from datetime import timedelta

    cutoff = (
        datetime.now(timezone.utc) - timedelta(hours=hours)
    ).isoformat()
    with _conn() as con:
        rows = con.execute(
            """
            SELECT * FROM tasks
            WHERE destination=? AND created_at >= ?
              AND (title LIKE ? OR title LIKE ?)
            """,
            (
                destination,
                cutoff,
                f"%{title[:20]}%",
                f"{title[:20]}%",
            ),
        ).fetchall()
    return [_row_to_task(r) for r in rows]


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        destination=Destination(row["destination"]),
        due_date=row["due_date"],
        priority=Priority(row["priority"]),
        needs_clarification=bool(row["needs_clarification"]),
        clarification_query=row["clarification_query"],
        status=TaskStatus(row["status"]),
        remote_id=row["remote_id"],
        remote_url=row["remote_url"],
        raw_input=row["raw_input"],
        created_at=row["created_at"],
    )
