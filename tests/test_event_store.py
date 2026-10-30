from __future__ import annotations

from pathlib import Path

from payments_platform.events.store import EventStore


def test_event_store_deduplicates_event_identity(tmp_path: Path) -> None:
    store = EventStore(tmp_path / "events.sqlite3")
    store.initialize()
    first = store.publish(
        event_id="evt-1",
        topic="payment.created.v1",
        event_key="pay-1",
        payload={"paymentId": "pay-1"},
        metadata={"traceId": "abc"},
    )
    second = store.publish(
        event_id="evt-1",
        topic="payment.created.v1",
        event_key="pay-1",
        payload={"paymentId": "pay-1"},
        metadata={"traceId": "abc"},
    )
    assert first is True
    assert second is False
    assert len(store.list()) == 1
