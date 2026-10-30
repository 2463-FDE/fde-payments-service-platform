from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from payments_platform.shared.clock import utc_now, utc_now_plus
from payments_platform.shared.db import connect

# Aggregate event statuses preserved from the single-process fixture so the
# frozen public v1 event shape keeps rendering for existing clients.
AGGREGATE_STATUSES = ("pending", "processing", "retry", "processed", "dead_letter")


class LeaseLostError(KeyError):
    """The lease expired and the delivery was handed to another poller."""


@dataclass(frozen=True)
class BusDelivery:
    delivery_id: int
    event_id: str
    consumer: str
    status: str
    attempts: int
    lease_id: str | None
    lease_expires_at: str | None
    last_error: str | None
    result: str | None
    updated_at: str


@dataclass(frozen=True)
class BusEvent:
    event_id: str
    topic: str
    event_key: str
    payload: dict[str, Any]
    metadata: dict[str, Any]
    producer: str
    published_at: str


class BusStore:
    """SQLite store for the event-bus fixture.

    Per-consumer deliveries carry at-least-once semantics: a poll leases the
    next available delivery, an unacked lease expires back to available, and a
    nack either retries or dead-letters after ``max_attempts``.
    """

    def __init__(self, path: Path, *, max_attempts: int = 3, lease_seconds: int = 30) -> None:
        self.path = path
        self.max_attempts = max_attempts
        self.lease_seconds = lease_seconds

    def initialize(self, subscriptions: dict[str, tuple[str, ...]]) -> None:
        with connect(self.path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS bus_events (
                    event_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    event_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    producer TEXT NOT NULL,
                    published_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_bus_events_key
                    ON bus_events(event_key, published_at);
                CREATE TABLE IF NOT EXISTS bus_subscriptions (
                    consumer TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    PRIMARY KEY (consumer, topic)
                );
                CREATE TABLE IF NOT EXISTS bus_deliveries (
                    delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL REFERENCES bus_events(event_id),
                    consumer TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK (status IN ('available', 'leased', 'acked', 'dead_letter')),
                    attempts INTEGER NOT NULL DEFAULT 0,
                    lease_id TEXT,
                    lease_expires_at TEXT,
                    last_error TEXT,
                    result TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE (event_id, consumer)
                );
                CREATE INDEX IF NOT EXISTS idx_bus_deliveries_poll
                    ON bus_deliveries(consumer, status, delivery_id);
                """
            )
            for consumer, topics in subscriptions.items():
                connection.executemany(
                    "INSERT OR IGNORE INTO bus_subscriptions (consumer, topic) VALUES (?, ?)",
                    [(consumer, topic) for topic in topics],
                )

    def publish(
        self,
        *,
        event_id: str,
        topic: str,
        event_key: str,
        payload: dict[str, Any],
        metadata: dict[str, Any],
        producer: str,
    ) -> bool:
        now = utc_now()
        with connect(self.path) as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO bus_events
                    (event_id, topic, event_key, payload_json, metadata_json,
                     producer, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    topic,
                    event_key,
                    json.dumps(payload, sort_keys=True),
                    json.dumps(metadata, sort_keys=True),
                    producer,
                    now,
                ),
            )
            if cursor.rowcount != 1:
                return False
            consumers = connection.execute(
                "SELECT consumer FROM bus_subscriptions WHERE topic = ? ORDER BY consumer",
                (topic,),
            ).fetchall()
            connection.executemany(
                """
                INSERT INTO bus_deliveries
                    (event_id, consumer, status, attempts, created_at, updated_at)
                VALUES (?, ?, 'available', 0, ?, ?)
                """,
                [(event_id, row["consumer"], now, now) for row in consumers],
            )
        return True

    def expire_stale_leases(self) -> int:
        """Return expired leases to available. Called on every poll."""
        with connect(self.path) as connection:
            cursor = connection.execute(
                """
                UPDATE bus_deliveries
                SET status = 'available', lease_id = NULL, lease_expires_at = NULL,
                    updated_at = ?
                WHERE status = 'leased' AND lease_expires_at < ?
                """,
                (utc_now(), utc_now()),
            )
        return cursor.rowcount

    def force_expire_leases(self, consumer: str | None = None) -> int:
        """Fixture control: expire every active lease to rehearse redelivery."""
        query = """
            UPDATE bus_deliveries
            SET status = 'available', lease_id = NULL, lease_expires_at = NULL,
                updated_at = ?
            WHERE status = 'leased'
        """
        parameters: list[Any] = [utc_now()]
        if consumer is not None:
            query += " AND consumer = ?"
            parameters.append(consumer)
        with connect(self.path) as connection:
            cursor = connection.execute(query, parameters)
        return cursor.rowcount

    def poll(
        self,
        consumer: str,
        *,
        limit: int = 1,
        lease_seconds: int | None = None,
    ) -> list[dict[str, Any]]:
        self.expire_stale_leases()
        lease_for = lease_seconds or self.lease_seconds
        leased: list[dict[str, Any]] = []
        with connect(self.path) as connection:
            rows = connection.execute(
                """
                SELECT d.delivery_id, d.attempts, e.*
                FROM bus_deliveries d
                JOIN bus_events e ON e.event_id = d.event_id
                WHERE d.consumer = ? AND d.status = 'available' AND d.attempts < ?
                ORDER BY e.published_at, d.delivery_id
                LIMIT ?
                """,
                (consumer, self.max_attempts, limit),
            ).fetchall()
            for row in rows:
                lease_id = uuid.uuid4().hex
                connection.execute(
                    """
                    UPDATE bus_deliveries
                    SET status = 'leased', attempts = attempts + 1, lease_id = ?,
                        lease_expires_at = ?, updated_at = ?
                    WHERE delivery_id = ?
                    """,
                    (lease_id, utc_now_plus(lease_for), utc_now(), row["delivery_id"]),
                )
                leased.append(
                    {
                        "deliveryId": row["delivery_id"],
                        "leaseId": lease_id,
                        "attempt": row["attempts"] + 1,
                        "event": {
                            "eventId": row["event_id"],
                            "topic": row["topic"],
                            "eventKey": row["event_key"],
                            "payload": json.loads(row["payload_json"]),
                            "metadata": json.loads(row["metadata_json"]),
                            "producer": row["producer"],
                            "publishedAt": row["published_at"],
                        },
                    }
                )
        return leased

    def ack(self, consumer: str, delivery_id: int, lease_id: str, result: str) -> None:
        with connect(self.path) as connection:
            cursor = connection.execute(
                """
                UPDATE bus_deliveries
                SET status = 'acked', result = ?, last_error = NULL,
                    lease_id = NULL, lease_expires_at = NULL, updated_at = ?
                WHERE delivery_id = ? AND consumer = ?
                    AND status = 'leased' AND lease_id = ?
                """,
                (result, utc_now(), delivery_id, consumer, lease_id),
            )
            if cursor.rowcount != 1:
                self._raise_lease_error(connection, consumer, delivery_id)

    def nack(self, consumer: str, delivery_id: int, lease_id: str, error: str) -> str:
        with connect(self.path) as connection:
            row = connection.execute(
                """
                SELECT attempts, status, lease_id FROM bus_deliveries
                WHERE delivery_id = ? AND consumer = ?
                """,
                (delivery_id, consumer),
            ).fetchone()
            if row is None:
                raise KeyError(f"delivery {delivery_id} for {consumer} not found")
            if row["status"] != "leased" or row["lease_id"] != lease_id:
                raise LeaseLostError(
                    f"delivery {delivery_id} lease was lost; redelivery already scheduled"
                )
            status = "dead_letter" if row["attempts"] >= self.max_attempts else "available"
            connection.execute(
                """
                UPDATE bus_deliveries
                SET status = ?, last_error = ?, lease_id = NULL,
                    lease_expires_at = NULL, updated_at = ?
                WHERE delivery_id = ?
                """,
                (status, error[:500], utc_now(), delivery_id),
            )
        return status

    @staticmethod
    def _raise_lease_error(connection: Any, consumer: str, delivery_id: int) -> None:
        row = connection.execute(
            "SELECT status FROM bus_deliveries WHERE delivery_id = ? AND consumer = ?",
            (delivery_id, consumer),
        ).fetchone()
        if row is None:
            raise KeyError(f"delivery {delivery_id} for {consumer} not found")
        raise LeaseLostError(
            f"delivery {delivery_id} is {row['status']}; the lease is no longer valid"
        )

    def replay(self, event_id: str, *, requested_by: str) -> BusEvent:
        original = self.get_event(event_id)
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
            producer=f"replay:{original.producer}",
        )
        return self.get_event(replay_id)

    def get_event(self, event_id: str) -> BusEvent:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM bus_events WHERE event_id = ?", (event_id,)
            ).fetchone()
        if row is None:
            raise KeyError(event_id)
        return BusEvent(
            event_id=row["event_id"],
            topic=row["topic"],
            event_key=row["event_key"],
            payload=json.loads(row["payload_json"]),
            metadata=json.loads(row["metadata_json"]),
            producer=row["producer"],
            published_at=row["published_at"],
        )

    def list_events(
        self, *, event_key: str | None = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        """Events with their aggregated delivery state, newest first.

        The aggregate keeps the v1 vocabulary (pending/processing/retry/
        processed/dead_letter) that the frozen public contract exposes.
        """
        query = "SELECT * FROM bus_events"
        parameters: tuple[Any, ...]
        if event_key:
            query += " WHERE event_key = ?"
            parameters = (event_key, limit)
        else:
            parameters = (limit,)
        query += " ORDER BY published_at DESC, event_id DESC LIMIT ?"
        with connect(self.path) as connection:
            rows = connection.execute(query, parameters).fetchall()
            events = []
            for row in rows:
                deliveries = connection.execute(
                    "SELECT * FROM bus_deliveries WHERE event_id = ? ORDER BY consumer",
                    (row["event_id"],),
                ).fetchall()
                events.append(self._event_with_aggregate(row, deliveries))
        return events

    @staticmethod
    def _event_with_aggregate(row: Any, deliveries: list[Any]) -> dict[str, Any]:
        statuses = {item["status"] for item in deliveries}
        attempts = max((item["attempts"] for item in deliveries), default=0)
        errors = [item["last_error"] for item in deliveries if item["last_error"]]
        if "dead_letter" in statuses:
            aggregate = "dead_letter"
        elif "leased" in statuses:
            aggregate = "processing"
        elif "available" in statuses:
            aggregate = "retry" if attempts > 0 else "pending"
        elif statuses == {"acked"}:
            aggregate = "processed"
        else:
            aggregate = "pending"
        return {
            "eventId": row["event_id"],
            "topic": row["topic"],
            "eventKey": row["event_key"],
            "payload": json.loads(row["payload_json"]),
            "metadata": json.loads(row["metadata_json"]),
            "producer": row["producer"],
            "status": aggregate,
            "attempts": attempts,
            "createdAt": row["published_at"],
            "lastError": errors[-1] if errors else None,
            "deliveries": [
                {
                    "consumer": item["consumer"],
                    "status": item["status"],
                    "attempts": item["attempts"],
                    "result": item["result"],
                    "lastError": item["last_error"],
                    "updatedAt": item["updated_at"],
                }
                for item in deliveries
            ],
        }

    def deliveries(self, consumer: str, *, limit: int = 200) -> list[BusDelivery]:
        with connect(self.path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM bus_deliveries
                WHERE consumer = ?
                ORDER BY delivery_id DESC LIMIT ?
                """,
                (consumer, limit),
            ).fetchall()
        return [
            BusDelivery(
                delivery_id=row["delivery_id"],
                event_id=row["event_id"],
                consumer=row["consumer"],
                status=row["status"],
                attempts=row["attempts"],
                lease_id=row["lease_id"],
                lease_expires_at=row["lease_expires_at"],
                last_error=row["last_error"],
                result=row["result"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def stats(self) -> dict[str, Any]:
        with connect(self.path) as connection:
            event_count = connection.execute("SELECT COUNT(*) AS n FROM bus_events").fetchone()
            rows = connection.execute(
                """
                SELECT consumer, status, COUNT(*) AS count
                FROM bus_deliveries GROUP BY consumer, status
                """
            ).fetchall()
            subscriptions = connection.execute(
                "SELECT consumer, topic FROM bus_subscriptions ORDER BY consumer, topic"
            ).fetchall()
        consumers: dict[str, dict[str, int]] = {}
        aggregate = {"available": 0, "leased": 0, "acked": 0, "dead_letter": 0}
        for row in rows:
            consumers.setdefault(
                row["consumer"],
                {"available": 0, "leased": 0, "acked": 0, "dead_letter": 0},
            )[row["status"]] = row["count"]
            aggregate[row["status"]] += row["count"]
        topics: dict[str, list[str]] = {}
        for row in subscriptions:
            topics.setdefault(row["consumer"], []).append(row["topic"])
        return {
            "transport": "sqlite-fixture-not-kafka",
            "events": event_count["n"],
            "deliveries": aggregate,
            "consumers": consumers,
            "subscriptions": topics,
            "maxAttempts": self.max_attempts,
        }

    def legacy_status_counts(self) -> dict[str, int]:
        """The v1 ``eventStats`` shape existing clients read."""
        counts = dict.fromkeys(AGGREGATE_STATUSES, 0)
        for event in self.list_events(limit=10_000):
            counts[str(event["status"])] += 1
        return counts
