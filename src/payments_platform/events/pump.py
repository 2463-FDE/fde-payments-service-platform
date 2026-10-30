from __future__ import annotations

from collections.abc import Callable

from payments_platform.events.models import CycleResult, PumpResult, StoredEvent
from payments_platform.events.relay import OutboxRelay
from payments_platform.events.store import EventStore
from payments_platform.observability import TRACE_ID, log_event

Handler = Callable[[StoredEvent], str]


class EventPump:
    def __init__(self, store: EventStore, handlers: dict[str, tuple[str, Handler]]) -> None:
        self.store = store
        self.handlers = handlers

    def drain_once(self) -> PumpResult:
        processed = failed = dead_lettered = 0
        for candidate in self.store.pending():
            event = self.store.begin_attempt(candidate.event_id)
            handler_entry = self.handlers.get(event.topic)
            if handler_entry is None:
                status = self.store.mark_failed(event.event_id, f"No handler for {event.topic}")
                failed += 1
                dead_lettered += int(status == "dead_letter")
                continue
            consumer, handler = handler_entry
            trace_token = TRACE_ID.set(str(event.metadata.get("traceId", "")))
            try:
                result = handler(event)
                self.store.mark_processed(event.event_id, consumer, result)
                log_event(
                    "fixture_event_processed",
                    eventId=event.event_id,
                    topic=event.topic,
                    consumer=consumer,
                    attempt=event.attempts,
                    result=result,
                )
                processed += 1
            except Exception as exc:  # the fixture records failures for diagnosis
                status = self.store.mark_failed(event.event_id, str(exc))
                log_event(
                    "fixture_event_failed",
                    eventId=event.event_id,
                    topic=event.topic,
                    consumer=consumer,
                    attempt=event.attempts,
                    status=status,
                    error=str(exc),
                )
                failed += 1
                dead_lettered += int(status == "dead_letter")
            finally:
                TRACE_ID.reset(trace_token)
        return PumpResult(processed=processed, failed=failed, dead_lettered=dead_lettered)


class PlatformCycle:
    def __init__(self, relay: OutboxRelay, pump: EventPump) -> None:
        self.relay = relay
        self.pump = pump

    def run(self, max_rounds: int = 8) -> CycleResult:
        relayed = processed = failed = dead_lettered = rounds = 0
        for _ in range(max_rounds):
            rounds += 1
            moved = self.relay.relay()
            relayed += moved
            result = self.pump.drain_once()
            processed += result.processed
            failed += result.failed
            dead_lettered += result.dead_lettered
            if result.failed:
                break
            if moved == 0 and result.processed == 0:
                break
        return CycleResult(
            relayed=relayed,
            processed=processed,
            failed=failed,
            dead_lettered=dead_lettered,
            rounds=rounds,
        )
