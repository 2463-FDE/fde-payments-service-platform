from __future__ import annotations

from fastapi.testclient import TestClient


def create_payment(
    client: TestClient,
    headers: dict[str, str],
    payload: dict[str, object],
    key: str = "test-key-payment-0001",
):
    return client.post(
        "/api/payments",
        headers={**headers, "Idempotency-Key": key},
        json=payload,
    )


def test_happy_path_reaches_balanced_settlement(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    response = create_payment(client, operator_headers, payment_payload)
    assert response.status_code == 201
    payment_id = response.json()["paymentId"]

    detail = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
    assert detail["payment"]["state"] == "settled"
    assert [event["topic"] for event in detail["events"]] == [
        "payment.created.v1",
        "ledger.posted.v1",
        "reconciliation.matched.v1",
    ]
    assert detail["journal"]["balanced"] is True
    assert detail["journal"]["debit"]["cents"] == 18_425
    assert detail["journal"]["credit"]["cents"] == 18_425
    assert detail["reconciliation"]["state"] == "matched"
    assert detail["reconciliation"]["difference"]["cents"] == 0


def test_idempotent_retry_returns_original_and_conflict_is_rejected(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    before = client.get("/api/bootstrap", headers=operator_headers).json()
    initial_balance = before["accounts"][0]["available"]["cents"]

    first = create_payment(client, operator_headers, payment_payload, "same-key-00000001")
    second = create_payment(client, operator_headers, payment_payload, "same-key-00000001")
    conflict_payload = {**payment_payload, "amount": "185.25"}
    conflict = create_payment(client, operator_headers, conflict_payload, "same-key-00000001")

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["idempotentReplay"] is True
    assert second.json()["paymentId"] == first.json()["paymentId"]
    assert conflict.status_code == 409

    after = client.get("/api/bootstrap", headers=operator_headers).json()
    assert after["accounts"][0]["available"]["cents"] == initial_balance - 18_425
    created = [
        item for item in after["payments"] if item["sourceSystem"] == "payment-control"
    ]
    assert len(created) == 1


def test_one_time_ledger_timeout_requires_a_new_cycle(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    payload = {**payment_payload, "simulation": "ledger-timeout-once"}
    response = create_payment(client, operator_headers, payload, "timeout-key-000001")
    payment_id = response.json()["paymentId"]

    first_detail = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
    assert first_detail["payment"]["state"] == "accepted"
    assert first_detail["events"][0]["status"] == "retry"
    assert "timed out" in first_detail["events"][0]["lastError"]
    assert first_detail["journal"] is None

    cycle = client.post("/api/operations/cycle", headers=operator_headers)
    assert cycle.status_code == 200
    assert cycle.json()["processed"] >= 3

    final_detail = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
    assert final_detail["payment"]["state"] == "settled"
    assert final_detail["journal"]["balanced"] is True
    assert final_detail["events"][0]["attempts"] == 2


def test_replay_does_not_duplicate_the_journal(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    response = create_payment(client, operator_headers, payment_payload, "replay-key-0000001")
    payment_id = response.json()["paymentId"]
    detail = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()
    source_event = next(
        event for event in detail["events"] if event["topic"] == "payment.created.v1"
    )

    replay = client.post(
        f"/api/events/{source_event['eventId']}/replay",
        headers={**operator_headers, "X-Confirm-Replay": "replay-local-event"},
    )
    assert replay.status_code == 200

    entries = client.get("/api/ledger/entries", headers=operator_headers).json()
    assert len(entries) == 1
    events = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()["events"]
    replayed = [event for event in events if event["eventId"].startswith("replay:")]
    assert len(replayed) == 1
    assert replayed[0]["status"] == "processed"
