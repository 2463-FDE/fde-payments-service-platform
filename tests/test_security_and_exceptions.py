from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient


def test_server_authorizes_actions_and_rejects_external_origins(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    assert client.get("/api/bootstrap").status_code == 401
    assert client.post(
        "/api/payments",
        headers={"X-Demo-Role": "auditor", "Idempotency-Key": "auditor-key-00001"},
        json=payment_payload,
    ).status_code == 403
    assert client.get(
        "/api/health",
        headers={"Origin": "https://bank.example"},
    ).status_code == 403

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.headers["x-content-type-options"] == "nosniff"
    assert "connect-src 'self'" in health.headers["content-security-policy"]
    assert health.json()["mode"] == "synthetic-local-only"


def test_mismatch_opens_exception_and_resolution_output_is_escaped(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    payload = {
        **payment_payload,
        "simulation": "clearing-amount-mismatch",
        "memo": "<script>window.attack()</script>",
    }
    created = client.post(
        "/api/payments",
        headers={**operator_headers, "Idempotency-Key": "mismatch-key-0001"},
        json=payload,
    )
    payment_id = created.json()["paymentId"]
    detail = client.get(f"/api/payments/{payment_id}", headers=operator_headers).json()

    assert detail["payment"]["state"] == "exception"
    assert detail["payment"]["memoDisplay"] == "&lt;script&gt;window.attack()&lt;/script&gt;"
    item = detail["reconciliation"]
    assert item["difference"]["cents"] == 137

    forbidden = client.post(
        f"/api/reconciliation/{item['reconciliationId']}/resolve",
        headers=operator_headers,
        json={"note": "Verified against the local fixture."},
    )
    assert forbidden.status_code == 403

    resolved = client.post(
        f"/api/reconciliation/{item['reconciliationId']}/resolve",
        headers={"X-Demo-Role": "reconciliation-analyst"},
        json={"note": "<b>Verified synthetic clearing file</b>"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["state"] == "resolved"
    assert resolved.json()["resolutionNoteDisplay"] == (
        "&lt;b&gt;Verified synthetic clearing file&lt;/b&gt;"
    )


def test_blocked_source_account_is_rejected(
    client: TestClient,
    operator_headers: dict[str, str],
    payment_payload: dict[str, object],
) -> None:
    payload = {**payment_payload, "from_account_id": "acct-morrowfield-review-9901"}
    response = client.post(
        "/api/payments",
        headers={**operator_headers, "Idempotency-Key": "blocked-key-00001"},
        json=payload,
    )
    assert response.status_code == 422
    assert "cannot initiate" in response.json()["detail"]


def test_change_briefs_are_explicitly_fictional_and_formative(
    client: TestClient,
    operator_headers: dict[str, str],
) -> None:
    briefs = client.get("/api/change-briefs", headers=operator_headers).json()
    assert [brief["week"] for brief in briefs] == [6, 7, 8, 9, 10]
    assert all(brief["fictional"] is True for brief in briefs)
    assert all(brief["formativeCoaching"] for brief in briefs)
    assert all("grade" not in str(brief).lower() for brief in briefs)
    assert all(brief.get("stretch") for brief in briefs)
    assert "document" in briefs[0]["request"]


def test_intake_documents_are_synthetic_and_scoped_to_seed_accounts() -> None:
    root = Path(__file__).resolve().parents[1] / "fixtures" / "intake-documents"
    manifest = json.loads((root / "manifest.json").read_text())
    assert manifest["fictional"] is True
    accounts = {"acct-morrowfield-ops-2048", "acct-morrowfield-reserve-7712"}
    routes = set()
    for doc in manifest["documents"]:
        assert (root / doc["file"]).stat().st_size > 0
        assert doc["accountId"] in accounts
        routes.add(doc["expected"]["route"])
    assert {"file", "human_review"} <= routes
    assert any(doc["expected"].get("embeddedInstruction") for doc in manifest["documents"])
