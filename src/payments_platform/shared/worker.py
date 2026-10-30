from __future__ import annotations

import json
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from payments_platform.events.models import PumpResult, StoredEvent
from payments_platform.observability import TRACE_ID, log_event
from payments_platform.shared.bus_client import BusClient, BusUnavailableError
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import connect

Handler = Callable[[StoredEvent], str]


@dataclass(frozen=True)
class DrainResult:
    relayed: int = 0
    processed: int = 0
    failed: int = 0
    dead_lettered: int = 0
    rounds: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "relayed": self.relayed,
            "processed": self.processed,
            "failed": self.failed,
            "dead_lettered": self.dead_lettered,
            "rounds": self.rounds,
        }


class ServiceWorker:
    """Per-service delivery loop: relay the local outbox to the bus, then
    poll this service's subscription and run its handlers.

    Outbox rows are marked dispatched only after the bus accepts them, so an
    unreachable bus leaves durable work behind that survives restart. Handler
    failures nack the delivery; the bus decides retry versus dead letter.
    """

    def __init__(
        self,
        *,
        service_name: str,
        consumer: str | None,
        outbox_db: Path,
        bus: BusClient,
        handlers: dict[str, Handler] | None = None,
    ) -> None:
        self.service_name = service_name
        self.consumer = consumer
        self.outbox_db = outbox_db
        self.bus = bus
        self.handlers = handlers or {}
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def relay_outbox(self) -> int:
        if not self.outbox_db.exists():
            return 0
        with connect(self.outbox_db) as connection:
            rows = connection.execute(
                """
                SELECT * FROM outbox
                WHERE dispatched_at IS NULL
                ORDER BY created_at, event_id
                """
            ).fetchall()
            relayed = 0
            for row in rows:
                metadata = json.loads(row["metadata_json"])
                metadata.setdefault("producer", self.service_name)
                accepted = self.bus.publish(
                    event_id=row["event_id"],
                    topic=row["topic"],
                    event_key=row["event_key"],
                    payload=json.loads(row["payload_json"]),
                    metadata=metadata,
                    producer=self.service_name,
                )
                connection.execute(
                    "UPDATE outbox SET dispatched_at = ? WHERE event_id = ?",
                    (utc_now(), row["event_id"]),
                )
                relayed += int(accepted)
        return relayed

    def consume_once(self, *, batch: int = 10) -> PumpResult:
        if self.consumer is None:
            return PumpResult()
        processed = failed = dead_lettered = 0
        for delivery in self.bus.poll(self.consumer, limit=batch):
            event_body = delivery["event"]
            event = StoredEvent(
                event_id=event_body["eventId"],
                topic=event_body["topic"],
                event_key=event_body["eventKey"],
                payload=event_body["payload"],
                metadata=event_body["metadata"],
                status="leased",
                attempts=int(delivery["attempt"]),
                created_at=event_body["publishedAt"],
            )
            handler = self.handlers.get(event.topic)
            trace_token = TRACE_ID.set(str(event.metadata.get("traceId", "")))
            try:
                if handler is None:
                    raise ValueError(f"No handler for {event.topic}")
                result = handler(event)
                self.bus.ack(
                    self.consumer,
                    delivery_id=int(delivery["deliveryId"]),
                    lease_id=str(delivery["leaseId"]),
                    result=result,
                )
                log_event(
                    "fixture_event_processed",
                    eventId=event.event_id,
                    topic=event.topic,
                    consumer=self.consumer,
                    attempt=event.attempts,
                    result=result,
                )
                processed += 1
            except Exception as exc:  # the fixture records failures for diagnosis
                outcome = self.bus.nack(
                    self.consumer,
                    delivery_id=int(delivery["deliveryId"]),
                    lease_id=str(delivery["leaseId"]),
                    error=str(exc),
                )
                log_event(
                    "fixture_event_failed",
                    eventId=event.event_id,
                    topic=event.topic,
                    consumer=self.consumer,
                    attempt=event.attempts,
                    status=outcome,
                    error=str(exc),
                )
                failed += 1
                dead_lettered += int(outcome == "dead_letter")
            finally:
                TRACE_ID.reset(trace_token)
        return PumpResult(processed=processed, failed=failed, dead_lettered=dead_lettered)

    def drain(self, max_rounds: int = 8) -> DrainResult:
        relayed = processed = failed = dead_lettered = rounds = 0
        for _ in range(max_rounds):
            rounds += 1
            moved = self.relay_outbox()
            relayed += moved
            result = self.consume_once()
            processed += result.processed
            failed += result.failed
            dead_lettered += result.dead_lettered
            if result.failed:
                # Stop so an operator can observe the retry state before the
                # next cycle picks the delivery up again.
                break
            if moved == 0 and result.processed == 0:
                break
        return DrainResult(
            relayed=relayed,
            processed=processed,
            failed=failed,
            dead_lettered=dead_lettered,
            rounds=rounds,
        )

    def start(self, interval_seconds: float) -> None:
        if self._thread is not None:
            return
        self._stop.clear()

        def loop() -> None:
            while not self._stop.wait(interval_seconds):
                try:
                    self.drain()
                except BusUnavailableError:
                    # The bus is down; durable outbox rows wait for it.
                    continue
                except Exception as exc:  # keep the loop alive for diagnosis
                    log_event("worker_loop_error", service=self.service_name, error=str(exc))

        self._thread = threading.Thread(
            target=loop, name=f"{self.service_name}-worker", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=5)
        self._thread = None
