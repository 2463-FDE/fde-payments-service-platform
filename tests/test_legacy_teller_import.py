"""Executable legacy obligations for the 1996 teller-import history.

The imported rows are frozen business history: always rendered, counted in
statements, never re-emitted as events, and never transitioned. Deleting or
"fixing" them breaks these tests, which is the point.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import Platform
from fastapi.testclient import TestClient

from payments_platform.payments.models import PaymentState
from payments_platform.payments.repository import (
    LEGACY_EXCEPTION_TOTAL_CENTS,
    LEGACY_SETTLED_TOTAL_CENTS,
    LegacyRecordFrozenError,
    PaymentRepository,
)


def test_teller_rows_survive_reseeding_and_keep_their_awkward_shapes(
    tmp_path: Path,
) -> None:
    repository = PaymentRepository(tmp_path / "payments.sqlite3")
    repository.initialize()
    repository.initialize()  # re-running setup must not duplicate history
    legacy = [item for item in repository.list() if item.source_system == "teller-import"]
    assert len(legacy) == 4
    assert all(item.schema_rev == 1 for item in legacy)
    assert all(item.idempotency_key.startswith("teller:") for item in legacy)
    # Pre-cutover masked formats stay verbatim; normalizing them would lie
    # about what the retired system recorded.
    masked = {item.beneficiary_account_masked for item in legacy}
    assert {"A/4471", "A/0052", "A/8102", "****9934"} == masked
    settled = sum(item.amount_cents for item in legacy if item.state == "settled")
    assert settled == LEGACY_SETTLED_TOTAL_CENTS
    exception = sum(item.amount_cents for item in legacy if item.state == "exception")
    assert exception == LEGACY_EXCEPTION_TOTAL_CENTS


def test_teller_rows_are_frozen_and_never_reach_the_bus(
    platform: Platform,
) -> None:
    with pytest.raises(LegacyRecordFrozenError):
        platform.gateway.app.state.runtime.payment_repository.update_state(
            "pay_teller_000214", PaymentState.EXCEPTION
        )
    # No teller payment has ever produced an event: the import predates the
    # event-driven platform and must never be replayed into it.
    bus = platform.bus_client()
    events = bus.get(
        "/bus/v1/events", headers=platform.internal_headers, params={"limit": 500}
    ).json()
    assert all(not event["eventKey"].startswith("pay_teller_") for event in events)


def test_statement_includes_legacy_history_with_pinned_totals(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    created = client.post(
        "/api/payments",
        headers={**operator_headers, "Idempotency-Key": "statement-key-0001"},
        json=payment_payload,
    )
    assert created.status_code == 201

    statement = client.get(
        "/api/accounts/acct-morrowfield-ops-2048/statement", headers=operator_headers
    ).json()
    entries = statement["entries"]
    legacy_entries = [item for item in entries if item["sourceSystem"] == "teller-import"]
    assert {item["paymentId"] for item in legacy_entries} == {
        "pay_teller_000214",
        "pay_teller_000401",
    }
    # 1996 history plus the fresh settlement, in one statement.
    assert statement["totals"]["legacySettled"]["cents"] == 120_000 + 7_550
    assert statement["totals"]["settled"]["cents"] == 120_000 + 7_550 + 18_425
    assert statement["tellerImportBatches"][0]["batch_id"] == "TLR-EXPORT-1996-11"

    missing = client.get("/api/accounts/acct-missing/statement", headers=operator_headers)
    assert missing.status_code == 404


def test_legacy_exception_is_a_visible_cross_store_inconsistency(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    """pay_teller_000455 is an exception with no reconciliation item anywhere.

    The inconsistency is inherited, deliberate and observable: the detail
    endpoint renders the payment, while the reconciliation service has no
    record of it. Modernization work has to decide what to do about it.
    """
    detail = client.get("/api/payments/pay_teller_000455", headers=operator_headers).json()
    assert detail["payment"]["state"] == "exception"
    assert detail["payment"]["sourceSystem"] == "teller-import"
    assert "never resolved" in detail["payment"]["failureReason"]
    assert detail["journal"] is None
    assert detail["reconciliation"] is None
    assert detail["dependencies"]["ledger"] == "up"
    # It is also absent from the analyst queue, because the queue belongs to
    # the reconciliation service and the teller system predates it.
    exceptions = client.get("/api/bootstrap", headers=operator_headers).json()["exceptions"]
    assert all(item["paymentId"] != "pay_teller_000455" for item in exceptions)
