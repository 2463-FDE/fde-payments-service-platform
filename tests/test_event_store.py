from __future__ import annotations

from pathlib import Path

import pytest

from payments_platform.bus.store import BusStore, LeaseLostError


def make_store(tmp_path: Path) -> BusStore:
    store = BusStore(tmp_path / "events.sqlite3", max_attempts=3, lease_seconds=30)
    store.initialize({"ledger": ("payment.created.v1",)})
    return store


def publish_one(store: BusStore, event_id: str = "evt-1") -> bool:
    return store.publish(
        event_id=event_id,
        topic="payment.created.v1",
        event_key="pay-1",
        payload={"paymentId": "pay-1"},
        metadata={"traceId": "abc"},
        producer="payment-gateway",
    )


def test_bus_deduplicates_event_identity_and_fans_out_once(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    assert publish_one(store) is True
    assert publish_one(store) is False
    events = store.list_events()
    assert len(events) == 1
    assert [item["consumer"] for item in events[0]["deliveries"]] == ["ledger"]


def test_lease_ack_marks_delivery_processed(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    publish_one(store)
    [delivery] = store.poll("ledger")
    assert delivery["attempt"] == 1
    store.ack("ledger", delivery["deliveryId"], delivery["leaseId"], "ok")
    assert store.list_events()[0]["status"] == "processed"
    assert store.poll("ledger") == []


def test_expired_lease_is_redelivered_with_higher_attempt(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    publish_one(store)
    [first] = store.poll("ledger")
    assert store.force_expire_leases("ledger") == 1
    [second] = store.poll("ledger")
    assert second["attempt"] == 2
    assert second["event"]["eventId"] == first["event"]["eventId"]
    # The first lease is now worthless: at-least-once delivery means the
    # original holder must not be able to ack late.
    with pytest.raises(LeaseLostError):
        store.ack("ledger", first["deliveryId"], first["leaseId"], "late")


def test_nack_retries_then_dead_letters_after_max_attempts(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    publish_one(store)
    outcomes = []
    for _ in range(3):
        [delivery] = store.poll("ledger")
        outcomes.append(
            store.nack("ledger", delivery["deliveryId"], delivery["leaseId"], "synthetic failure")
        )
    assert outcomes == ["available", "available", "dead_letter"]
    assert store.poll("ledger") == []
    assert store.list_events()[0]["status"] == "dead_letter"
    assert store.stats()["deliveries"]["dead_letter"] == 1


def test_replay_clones_the_event_with_provenance(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    publish_one(store)
    clone = store.replay("evt-1", requested_by="operator")
    assert clone.metadata["replayOf"] == "evt-1"
    assert clone.metadata["replayRequestedBy"] == "operator"
    assert len(store.list_events()) == 2
