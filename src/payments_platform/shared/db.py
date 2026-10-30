from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from payments_platform.shared.clock import utc_now


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def ensure_outbox(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS outbox (
            event_id TEXT PRIMARY KEY,
            topic TEXT NOT NULL,
            event_key TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            dispatched_at TEXT
        )
        """
    )


def append_outbox(
    connection: sqlite3.Connection,
    *,
    event_id: str,
    topic: str,
    event_key: str,
    payload: dict[str, Any],
    metadata: dict[str, Any],
) -> bool:
    cursor = connection.execute(
        """
        INSERT OR IGNORE INTO outbox
            (event_id, topic, event_key, payload_json, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            event_id,
            topic,
            event_key,
            json.dumps(payload, sort_keys=True),
            json.dumps(metadata, sort_keys=True),
            utc_now(),
        ),
    )
    return cursor.rowcount == 1
