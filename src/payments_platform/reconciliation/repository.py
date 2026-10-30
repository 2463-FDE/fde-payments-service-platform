from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from payments_platform.reconciliation.models import ReconciliationItem
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import append_outbox, connect, ensure_outbox


class ReconciliationRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        with connect(self.path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS reconciliation_items (
                    reconciliation_id TEXT PRIMARY KEY,
                    payment_id TEXT NOT NULL UNIQUE,
                    journal_id TEXT NOT NULL UNIQUE,
                    clearing_reference TEXT NOT NULL UNIQUE,
                    expected_cents INTEGER NOT NULL,
                    clearing_cents INTEGER NOT NULL,
                    difference_cents INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    state TEXT NOT NULL,
                    reason TEXT,
                    resolution_note_display TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            ensure_outbox(connection)

    def reconcile(
        self,
        *,
        payment_id: str,
        journal_id: str,
        expected_cents: int,
        currency: str,
        simulation: str,
        trace_id: str,
    ) -> tuple[ReconciliationItem, bool]:
        with connect(self.path) as connection:
            existing = connection.execute(
                "SELECT * FROM reconciliation_items WHERE payment_id = ?", (payment_id,)
            ).fetchone()
            if existing is not None:
                return self._from_row(existing), True

            clearing_cents = (
                expected_cents + 137
                if simulation == "clearing-amount-mismatch"
                else expected_cents
            )
            difference_cents = clearing_cents - expected_cents
            matched = difference_cents == 0
            state = "matched" if matched else "exception"
            reason = None if matched else "Clearing amount differs from the posted journal."
            reconciliation_id = f"recon_{uuid.uuid4().hex[:16]}"
            clearing_reference = f"CLR-{payment_id[-8:].upper()}"
            now = utc_now()
            connection.execute(
                """
                INSERT INTO reconciliation_items (
                    reconciliation_id, payment_id, journal_id, clearing_reference,
                    expected_cents, clearing_cents, difference_cents, currency,
                    state, reason, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    reconciliation_id,
                    payment_id,
                    journal_id,
                    clearing_reference,
                    expected_cents,
                    clearing_cents,
                    difference_cents,
                    currency,
                    state,
                    reason,
                    now,
                    now,
                ),
            )
            topic = "reconciliation.matched.v1" if matched else "reconciliation.exception.v1"
            append_outbox(
                connection,
                event_id=f"{topic}:{payment_id}",
                topic=topic,
                event_key=payment_id,
                payload={
                    "paymentId": payment_id,
                    "reconciliationId": reconciliation_id,
                    "differenceCents": difference_cents,
                    "reason": reason,
                },
                metadata={"traceId": trace_id, "schemaVersion": 1},
            )
            row = connection.execute(
                """
                SELECT * FROM reconciliation_items
                WHERE reconciliation_id = ?
                """,
                (reconciliation_id,),
            ).fetchone()
        if row is None:
            raise RuntimeError("Reconciliation write did not persist.")
        return self._from_row(row), False

    def resolve(self, reconciliation_id: str, resolution_note_display: str) -> ReconciliationItem:
        with connect(self.path) as connection:
            current = connection.execute(
                """
                SELECT * FROM reconciliation_items
                WHERE reconciliation_id = ?
                """,
                (reconciliation_id,),
            ).fetchone()
            if current is None:
                raise KeyError(reconciliation_id)
            if current["state"] != "exception":
                raise ValueError("Only an open exception can be resolved.")
            connection.execute(
                """
                UPDATE reconciliation_items
                SET state = 'resolved', resolution_note_display = ?, updated_at = ?
                WHERE reconciliation_id = ?
                """,
                (resolution_note_display, utc_now(), reconciliation_id),
            )
            row = connection.execute(
                """
                SELECT * FROM reconciliation_items
                WHERE reconciliation_id = ?
                """,
                (reconciliation_id,),
            ).fetchone()
        if row is None:
            raise RuntimeError("Resolution write did not persist.")
        return self._from_row(row)

    def get_for_payment(self, payment_id: str) -> ReconciliationItem | None:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM reconciliation_items WHERE payment_id = ?", (payment_id,)
            ).fetchone()
        return self._from_row(row) if row is not None else None

    def get(self, reconciliation_id: str) -> ReconciliationItem:
        with connect(self.path) as connection:
            row = connection.execute(
                """
                SELECT * FROM reconciliation_items
                WHERE reconciliation_id = ?
                """,
                (reconciliation_id,),
            ).fetchone()
        if row is None:
            raise KeyError(reconciliation_id)
        return self._from_row(row)

    def list(self, limit: int = 100) -> list[ReconciliationItem]:
        with connect(self.path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM reconciliation_items
                ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._from_row(row) for row in rows]

    @staticmethod
    def _from_row(row: Any) -> ReconciliationItem:
        return ReconciliationItem(
            reconciliation_id=row["reconciliation_id"],
            payment_id=row["payment_id"],
            journal_id=row["journal_id"],
            clearing_reference=row["clearing_reference"],
            expected_cents=row["expected_cents"],
            clearing_cents=row["clearing_cents"],
            difference_cents=row["difference_cents"],
            currency=row["currency"],
            state=row["state"],
            reason=row["reason"],
            resolution_note_display=row["resolution_note_display"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
