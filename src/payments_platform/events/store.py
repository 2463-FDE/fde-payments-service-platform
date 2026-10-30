from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from payments_platform.events.models import StoredEvent
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import connect


class EventStore:
    def __init__(self, path: Path, *, max_attempts: int = 3) -> None:
        self.path = path
        self.max_attempts = max_attempts

    def initialize(self) -> None:
        with connect(self.path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    event_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_events_pending
                    ON events(status, created_at);
                CREATE TABLE IF NOT EXISTS deliveries (
                    event_id TEXT NOT NULL,
                    consumer TEXT NOT NULL,
                    result TEXT NOT NULL,
                    processed_at TEXT NOT NULL,
                    PRIMARY KEY (event_id, consumer)
                );
                """
            )

    def publish(
        self,
        *,
        event_id: str,
        topic: str,
        event_key: str,
        payload: dict[str, Any],
        metadata: dict[str, Any],
    ) -> bool:
        now = utc_now()
        with connect(self.path) as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO events
                    (event_id, topic, event_key, payload_json, metadata_json,
                     status, attempts, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'pending', 0, ?, ?)
                """,
                (
                    event_id,
                    topic,
                    event_key,
                    json.dumps(payload, sort_keys=True),
                    json.dumps(metadata, sort_keys=True),
                    now,
                    now,
                ),
            )
            return cursor.rowcount == 1

    def pending(self, limit: int = 100) -> list[StoredEvent]:
        with connect(self.path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM events
                WHERE status IN ('pending', 'retry') AND attempts < ?
                ORDER BY created_at, event_id
                LIMIT ?
                """,
                (self.max_attempts, limit),
            ).fetchall()
        return [self._from_row(row) for row in rows]

    def begin_attempt(self, event_id: str) -> StoredEvent:
        with connect(self.path) as connection:
            connection.execute(
                """
                UPDATE events
                SET status = 'processing', attempts = attempts + 1, updated_at = ?
                WHERE event_id = ?
                """,
                (utc_now(), event_id),
            )
            row = connection.execute(
                "SELECT * FROM events WHERE event_id = ?", (event_id,)
            ).fetchone()
        if row is None:
            raise KeyError(event_id)
        return self._from_row(row)

    def mark_processed(self, event_id: str, consumer: str, result: str) -> None:
        now = utc_now()
        with connect(self.path) as connection:
            connection.execute(
                """
                UPDATE events
                SET status = 'processed', updated_at = ?, last_error = NULL
                WHERE event_id = ?
                """,
                (now, event_id),
            )
            connection.execute(
                """
                INSERT OR REPLACE INTO deliveries
                    (event_id, consumer, result, processed_at)
                VALUES (?, ?, ?, ?)
                """,
                (event_id, consumer, result, now),
            )

    def mark_failed(self, event_id: str, error: str) -> str:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT attempts FROM events WHERE event_id = ?", (event_id,)
            ).fetchone()
            if row is None:
                raise KeyError(event_id)
            status = "dead_letter" if row["attempts"] >= self.max_attempts else "retry"
            connection.execute(
                """
                UPDATE events
                SET status = ?, updated_at = ?, last_error = ?
                WHERE event_id = ?
                """,
                (status, utc_now(), error[:500], event_id),
            )
        return status

    def clone_for_replay(self, event_id: str, *, requested_by: str) -> StoredEvent:
        original = self.get(event_id)
        replay_id = f"replay:{uuid.uuid4()}"
        metadata = {
            **original.metadata,
            "replayOf": original.event_id,
            "replayRequestedBy": requested_by,
        }
        self.publish(
            event_id=replay_id,
            topic=original.topic,
            event_key=original.event_key,
            payload=original.payload,
            metadata=metadata,
        )
        return self.get(replay_id)

    def get(self, event_id: str) -> StoredEvent:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM events WHERE event_id = ?", (event_id,)
            ).fetchone()
        if row is None:
            raise KeyError(event_id)
        return self._from_row(row)

    def list(self, *, event_key: str | None = None, limit: int = 200) -> list[StoredEvent]:
        query = "SELECT * FROM events"
        parameters: tuple[Any, ...]
        if event_key:
            query += " WHERE event_key = ?"
            parameters = (event_key, limit)
        else:
            parameters = (limit,)
        query += " ORDER BY created_at DESC, event_id DESC LIMIT ?"
        with connect(self.path) as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [self._from_row(row) for row in rows]

    def stats(self) -> dict[str, int]:
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT status, COUNT(*) AS count FROM events GROUP BY status"
            ).fetchall()
        stats = {"pending": 0, "retry": 0, "processed": 0, "dead_letter": 0}
        stats.update({row["status"]: row["count"] for row in rows})
        return stats

    @staticmethod
    def _from_row(row: Any) -> StoredEvent:
        return StoredEvent(
            event_id=row["event_id"],
            topic=row["topic"],
            event_key=row["event_key"],
            payload=json.loads(row["payload_json"]),
            metadata=json.loads(row["metadata_json"]),
            status=row["status"],
            attempts=row["attempts"],
            created_at=row["created_at"],
            last_error=row["last_error"],
        )
