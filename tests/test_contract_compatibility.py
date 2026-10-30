"""The public v1 contract is frozen: these tests fail on any removed or
renamed key that the legacy branch terminal still reads.

contracts/public/v1/*.frozen.json documents the obligation; this file
enforces it against live responses, not source strings.
"""

from __future__ import annotations

import json
from pathlib import Path

from conftest import Platform
from fastapi.testclient import TestClient

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts" / "public" / "v1"


def frozen_keys(name: str, field: str = "frozenKeys") -> set[str]:
    return set(json.loads((CONTRACTS / name).read_text())[field])


def test_created_payment_keeps_every_frozen_v1_key(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    created = client.post(
        "/api/payments",
        headers={**operator_headers, "Idempotency-Key": "contract-key-00001"},
        json=payment_payload,
    ).json()
    assert frozen_keys("payment.frozen.json") <= set(created)
    assert isinstance(created["amount"]["cents"], int)
    assert created["amount"]["display"].startswith("$")


def test_payment_detail_envelope_and_event_rows_keep_frozen_keys(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    created = client.post(
        "/api/payments",
        headers={**operator_headers, "Idempotency-Key": "contract-key-00002"},
        json=payment_payload,
    ).json()
    detail = client.get(
        f"/api/payments/{created['paymentId']}", headers=operator_headers
    ).json()
    assert frozen_keys("payment-detail.frozen.json") <= set(detail)
    assert frozen_keys("payment-detail.frozen.json", "journalFrozenKeys") <= set(
        detail["journal"]
    )
    assert frozen_keys("payment-detail.frozen.json", "reconciliationFrozenKeys") <= set(
        detail["reconciliation"]
    )
    for event in detail["events"]:
        assert frozen_keys("event.frozen.json") <= set(event)
        assert event["status"] in {"pending", "processing", "retry", "processed", "dead_letter"}


def test_legacy_branch_terminal_still_works_against_the_live_api(
    platform: Platform,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    """Run the real legacy client code against the composed gateway.

    The terminal raises ContractViolation (exit code 2) when a frozen key
    disappears, so this is the executable old-client compatibility check.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "branch_terminal", CONTRACTS.parents[2] / "clients" / "branch_terminal.py"
    )
    terminal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(terminal)

    def fake_request(base, path, role, *, method="GET", headers=None, body=None):
        send_headers = {"X-Demo-Role": role, **(headers or {})}
        if method == "GET":
            response = platform.gateway.get(path, headers=send_headers)
        else:
            response = platform.gateway.post(path, headers=send_headers, content=body)
        return response.json(), response.status_code

    original = terminal._request
    terminal._request = fake_request
    try:
        with platform.gateway:
            created = platform.gateway.post(
                "/api/payments",
                headers={**operator_headers, "Idempotency-Key": "terminal-key-00001"},
                json=payment_payload,
            ).json()
            assert terminal.cmd_health("", "operator") == 0
            assert terminal.cmd_list("", "operator") == 0
            assert terminal.cmd_show("", "operator", created["paymentId"]) == 0
            assert terminal.cmd_show("", "operator", "pay_teller_000214") == 0
    finally:
        terminal._request = original
