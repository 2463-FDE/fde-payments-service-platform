from __future__ import annotations

from pathlib import Path

import httpx
from conftest import Platform, build_platform
from fastapi.testclient import TestClient

from payments_platform.api import create_app
from payments_platform.config import Settings
from payments_platform.shared.db import connect


def create_payment(
    client: TestClient,
    headers: dict[str, str],
    payload: dict[str, object],
    key: str,
):
    return client.post(
        "/api/payments",
        headers={**headers, "Idempotency-Key": key},
        json=payload,
    )


def test_internal_apis_reject_callers_without_the_fixture_token(
    platform: Platform,
) -> None:
    assert platform.ledger_client().get("/internal/v1/journal-entries").status_code == 401
    assert platform.reconciliation_client().get("/internal/v1/items").status_code == 401
    assert platform.bus_client().get("/bus/v1/stats").status_code == 401
    # Health stays open so the launcher and diagnosis tooling can probe it.
    assert platform.bus_client().get("/bus/v1/health").status_code == 200


def test_payments_survive_a_down_ledger_and_catch_up_after_restart(
    tmp_path: Path,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    degraded = build_platform(tmp_path / "fixture", ledger_up=False)
    with degraded.gateway as gateway:
        created = create_payment(gateway, operator_headers, payment_payload, "degraded-key-0001")
        assert created.status_code == 201
        payment_id = created.json()["paymentId"]

        health = gateway.get("/api/platform/health", headers=operator_headers).json()
        assert health["services"]["ledger"]["status"] == "down"
        assert "ledger" in health["degraded"]

        detail = gateway.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
        assert detail["payment"]["state"] == "accepted"
        assert detail["journal"] is None
        assert detail["dependencies"]["ledger"] == "down"

        cycle = gateway.post("/api/operations/cycle", headers=operator_headers).json()
        assert "ledger" in cycle["degraded"]

    # The "restarted" gateway reaches the ledger service again; the pending
    # delivery is still waiting on the bus, so one cycle settles the payment.
    recovered = build_platform(tmp_path / "fixture")
    with recovered.gateway as gateway:
        cycle = gateway.post("/api/operations/cycle", headers=operator_headers).json()
        assert cycle["degraded"] == []
        assert cycle["processed"] >= 3
        detail = gateway.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
        assert detail["payment"]["state"] == "settled"
        assert detail["journal"]["balanced"] is True


def test_outbox_rows_survive_a_bus_outage_and_relay_after_recovery(
    tmp_path: Path,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    # First boot: the bus fixture process is unreachable. Payment acceptance
    # must still commit the state and outbox row in one local transaction.
    data_dir = tmp_path / "fixture"
    settings = Settings(
        data_dir=data_dir, auto_process=True, trace_log=False, worker_enabled=False
    )
    dead = httpx.Client(base_url="http://127.0.0.1:9", timeout=0.2)
    isolated_gateway = create_app(
        settings, bus_http=dead, ledger_http=dead, reconciliation_http=dead
    )
    with TestClient(isolated_gateway) as gateway:
        created = create_payment(gateway, operator_headers, payment_payload, "outage-key-00001")
        assert created.status_code == 201
        payment_id = created.json()["paymentId"]
        cycle = gateway.post("/api/operations/cycle", headers=operator_headers).json()
        assert "event-bus" in cycle["degraded"]

    with connect(settings.payment_db) as connection:
        row = connection.execute(
            "SELECT dispatched_at FROM outbox WHERE event_key = ?", (payment_id,)
        ).fetchone()
    assert row is not None and row["dispatched_at"] is None

    # Restart with every process reachable: the durable outbox row relays and
    # the payment settles without re-entering the request.
    recovered = build_platform(data_dir)
    with recovered.gateway as gateway:
        cycle = gateway.post("/api/operations/cycle", headers=operator_headers).json()
        assert cycle["relayed"] >= 1
        detail = gateway.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
        assert detail["payment"]["state"] == "settled"


def test_interrupted_delivery_is_redelivered_and_stays_idempotent(
    platform: Platform,
    operator_headers: dict[str, str],
) -> None:
    bus = platform.bus_client()
    headers = platform.internal_headers
    published = bus.post(
        "/bus/v1/events",
        headers=headers,
        json={
            "event_id": "payment-created:pay_interrupted01",
            "topic": "payment.created.v1",
            "event_key": "pay_interrupted01",
            "payload": {
                "paymentId": "pay_interrupted01",
                "fromAccountId": "acct-morrowfield-ops-2048",
                "amountCents": 5_000,
                "currency": "USD",
                "simulation": "standard",
            },
            "metadata": {"traceId": "a" * 32, "schemaVersion": 1},
            "producer": "payment-gateway",
        },
    )
    assert published.status_code == 201

    # A worker leases the delivery and crashes before acking.
    poll = bus.post("/bus/v1/consumers/ledger/poll", headers=headers, json={"limit": 1})
    [delivery] = poll.json()["deliveries"]
    assert delivery["attempt"] == 1

    # While the lease is held nothing else can take the work.
    empty = bus.post("/bus/v1/consumers/ledger/poll", headers=headers, json={"limit": 1})
    assert empty.json()["deliveries"] == []

    # The restarted fixture expires the lease; the ledger drains it once.
    expired = bus.post("/bus/v1/leases/expire", headers=headers)
    assert expired.json()["expired"] == 1
    drained = platform.ledger_client().post("/internal/v1/worker/drain", headers=headers).json()
    assert drained["processed"] == 1

    entries = platform.ledger_client().get("/internal/v1/journal-entries", headers=headers).json()
    matching = [item for item in entries if item and item["paymentId"] == "pay_interrupted01"]
    assert len(matching) == 1
    event = bus.get(
        "/bus/v1/events/payment-created:pay_interrupted01", headers=headers
    ).json()
    ledger_delivery = next(
        item for item in event["deliveries"] if item["consumer"] == "ledger"
    )
    assert ledger_delivery["attempts"] == 2
    assert ledger_delivery["status"] == "acked"


def test_platform_health_reports_every_process(client: TestClient) -> None:
    health = client.get("/api/platform/health", headers={"X-Demo-Role": "auditor"}).json()
    assert set(health["services"]) == {
        "payment-gateway",
        "ledger",
        "reconciliation",
        "event-bus",
    }
    assert health["degraded"] == []
    assert health["bus"]["transport"] == "sqlite-fixture-not-kafka"
