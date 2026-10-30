from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from typing import Any

from payments_platform.payments.models import AccountRecord, PaymentRecord, PaymentState
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import append_outbox, connect, ensure_outbox

SEED_ACCOUNTS = (
    (
        "acct-morrowfield-ops-2048",
        "Operating account 2048",
        "North Pier Bicycle Works",
        24_875_32,
        "USD",
        "open",
    ),
    (
        "acct-morrowfield-reserve-7712",
        "Reserve account 7712",
        "Juniper Street Foods",
        9_640_18,
        "USD",
        "open",
    ),
    (
        "acct-morrowfield-review-9901",
        "Review-only account 9901",
        "Morrowfield Training Fixture",
        6_250_00,
        "USD",
        "blocked",
    ),
)


class InsufficientFundsError(ValueError):
    pass


class AccountUnavailableError(ValueError):
    pass


class LegacyRecordFrozenError(ValueError):
    """Teller-import records are compatibility obligations, not working state."""


# One fixed batch imported from the retired Morrowfield Teller system at the
# 1996 cutover. These rows are deliberately awkward but safe: whole-dollar
# amounts, teller memo codes, pre-cutover masked formats, and one exception
# that has no matching reconciliation item in any sibling store. They are
# frozen history: never re-emitted, never transitioned, always rendered.
TELLER_IMPORT_BATCH = (
    "TLR-EXPORT-1996-11",
    "1996-11-04T06:00:00.000Z",
    "teller-fixed-width-v3",
    4,
    "crc32:9f41aa02",
    "Monthly branch export; journals archived to microfiche before import.",
)

SEED_TELLER_PAYMENTS = (
    (
        "pay_teller_000214",
        "teller:000214",
        "acct-morrowfield-ops-2048",
        "Granite Row Mercantile",
        "A/4471",
        120_000,
        "T37/REV PAYROLL ADVANCE",
        "settled",
        None,
        "1996-11-01T09:12:00.000Z",
    ),
    (
        "pay_teller_000389",
        "teller:000389",
        "acct-morrowfield-reserve-7712",
        "Calder Printing Co",
        "A/0052",
        45_000,
        "T11 VENDOR DRAFT",
        "settled",
        None,
        "1996-11-02T14:40:00.000Z",
    ),
    (
        "pay_teller_000401",
        "teller:000401",
        "acct-morrowfield-ops-2048",
        "Juniper Street Foods",
        "****9934",
        7_550,
        "T90/ADJ MICROFICHE REF 114-B",
        "settled",
        None,
        "1996-11-03T10:05:00.000Z",
    ),
    (
        "pay_teller_000455",
        "teller:000455",
        "acct-morrowfield-reserve-7712",
        "Harlan Field Services",
        "A/8102",
        230_000,
        "T42 CONTRACT RETAINER",
        "exception",
        "Teller batch flagged a beneficiary mismatch at the import cutover; "
        "never resolved before the teller system was retired.",
        "1996-11-04T05:55:00.000Z",
    ),
)

# Executable invariant: the teller history is immutable, so these totals can
# never change. Tests and the statement endpoint pin them.
LEGACY_SETTLED_TOTAL_CENTS = 120_000 + 45_000 + 7_550
LEGACY_EXCEPTION_TOTAL_CENTS = 230_000


class PaymentRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        with connect(self.path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    customer_name TEXT NOT NULL,
                    available_cents INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS payments (
                    payment_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    request_hash TEXT NOT NULL,
                    from_account_id TEXT NOT NULL REFERENCES accounts(account_id),
                    beneficiary_name TEXT NOT NULL,
                    beneficiary_account_masked TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    memo_display TEXT NOT NULL,
                    simulation TEXT NOT NULL,
                    state TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    failure_reason TEXT,
                    source_system TEXT NOT NULL DEFAULT 'payment-control',
                    legacy_reference TEXT,
                    schema_rev INTEGER NOT NULL DEFAULT 2
                );
                CREATE INDEX IF NOT EXISTS idx_payments_created
                    ON payments(created_at DESC);
                CREATE TABLE IF NOT EXISTS teller_import_batches (
                    batch_id TEXT PRIMARY KEY,
                    imported_at TEXT NOT NULL,
                    source_format TEXT NOT NULL,
                    record_count INTEGER NOT NULL,
                    checksum TEXT NOT NULL,
                    notes TEXT NOT NULL
                );
                """
            )
            ensure_outbox(connection)
            connection.executemany(
                """
                INSERT OR IGNORE INTO accounts
                    (account_id, display_name, customer_name, available_cents, currency, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                SEED_ACCOUNTS,
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO teller_import_batches
                    (batch_id, imported_at, source_format, record_count, checksum, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                TELLER_IMPORT_BATCH,
            )
            batch_imported_at = TELLER_IMPORT_BATCH[1]
            connection.executemany(
                """
                INSERT OR IGNORE INTO payments (
                    payment_id, idempotency_key, request_hash, from_account_id,
                    beneficiary_name, beneficiary_account_masked, amount_cents,
                    currency, memo_display, simulation, state, created_at,
                    updated_at, failure_reason, source_system, legacy_reference,
                    schema_rev
                ) VALUES (?, ?, 'legacy-teller-import', ?, ?, ?, ?, 'USD', ?,
                          'standard', ?, ?, ?, ?, 'teller-import', ?, 1)
                """,
                [
                    (
                        payment_id,
                        idempotency_key,
                        from_account_id,
                        beneficiary_name,
                        masked,
                        amount_cents,
                        memo,
                        state,
                        created_at,
                        batch_imported_at,
                        failure_reason,
                        idempotency_key.removeprefix("teller:"),
                    )
                    for (
                        payment_id,
                        idempotency_key,
                        from_account_id,
                        beneficiary_name,
                        masked,
                        amount_cents,
                        memo,
                        state,
                        failure_reason,
                        created_at,
                    ) in SEED_TELLER_PAYMENTS
                ],
            )

    def create(
        self,
        *,
        idempotency_key: str,
        request_hash: str,
        from_account_id: str,
        beneficiary_name: str,
        beneficiary_account_masked: str,
        amount_cents: int,
        memo_display: str,
        simulation: str,
        trace_id: str,
    ) -> tuple[PaymentRecord, bool]:
        with connect(self.path) as connection:
            existing = connection.execute(
                "SELECT * FROM payments WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing is not None:
                if existing["request_hash"] != request_hash:
                    raise sqlite3.IntegrityError("idempotency-conflict")
                return self._payment_from_row(existing), True

            account = connection.execute(
                "SELECT * FROM accounts WHERE account_id = ?", (from_account_id,)
            ).fetchone()
            if account is None or account["status"] != "open":
                raise AccountUnavailableError("The source account cannot initiate payments.")
            if account["available_cents"] < amount_cents:
                raise InsufficientFundsError("The source account has insufficient available funds.")

            now = utc_now()
            payment_id = f"pay_{uuid.uuid4().hex[:16]}"
            connection.execute(
                """
                INSERT INTO payments (
                    payment_id, idempotency_key, request_hash, from_account_id,
                    beneficiary_name, beneficiary_account_masked, amount_cents,
                    currency, memo_display, simulation, state, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payment_id,
                    idempotency_key,
                    request_hash,
                    from_account_id,
                    beneficiary_name,
                    beneficiary_account_masked,
                    amount_cents,
                    account["currency"],
                    memo_display,
                    simulation,
                    PaymentState.ACCEPTED.value,
                    now,
                    now,
                ),
            )
            connection.execute(
                """
                UPDATE accounts
                SET available_cents = available_cents - ?
                WHERE account_id = ?
                """,
                (amount_cents, from_account_id),
            )
            append_outbox(
                connection,
                event_id=f"payment-created:{payment_id}",
                topic="payment.created.v1",
                event_key=payment_id,
                payload={
                    "paymentId": payment_id,
                    "fromAccountId": from_account_id,
                    "amountCents": amount_cents,
                    "currency": account["currency"],
                    "simulation": simulation,
                },
                metadata={"traceId": trace_id, "schemaVersion": 1},
            )
            row = connection.execute(
                "SELECT * FROM payments WHERE payment_id = ?", (payment_id,)
            ).fetchone()
        if row is None:
            raise RuntimeError("Payment write did not persist.")
        return self._payment_from_row(row), False

    def update_state(
        self,
        payment_id: str,
        state: PaymentState,
        *,
        failure_reason: str | None = None,
    ) -> str:
        with connect(self.path) as connection:
            existing = connection.execute(
                "SELECT state, source_system FROM payments WHERE payment_id = ?", (payment_id,)
            ).fetchone()
            if existing is None:
                raise KeyError(payment_id)
            if existing["source_system"] == "teller-import":
                raise LegacyRecordFrozenError(
                    "Teller-import payments are frozen history and cannot change state."
                )
            if existing["state"] == state.value:
                return "duplicate-state-ignored"
            connection.execute(
                """
                UPDATE payments
                SET state = ?, failure_reason = ?, updated_at = ?
                WHERE payment_id = ?
                """,
                (state.value, failure_reason, utc_now(), payment_id),
            )
        return f"payment-{state.value}"

    def get(self, payment_id: str) -> PaymentRecord:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM payments WHERE payment_id = ?", (payment_id,)
            ).fetchone()
        if row is None:
            raise KeyError(payment_id)
        return self._payment_from_row(row)

    def list(self, limit: int = 50) -> list[PaymentRecord]:
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT * FROM payments ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._payment_from_row(row) for row in rows]

    def accounts(self) -> list[AccountRecord]:
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT * FROM accounts ORDER BY display_name"
            ).fetchall()
        return [
            AccountRecord(
                account_id=row["account_id"],
                display_name=row["display_name"],
                customer_name=row["customer_name"],
                available_cents=row["available_cents"],
                currency=row["currency"],
                status=row["status"],
            )
            for row in rows
        ]

    def statement(self, account_id: str) -> dict[str, Any]:
        """Account statement across both source systems.

        The teller-import history must stay in the totals forever; the sums
        are pinned by tests as an executable business invariant.
        """
        with connect(self.path) as connection:
            account = connection.execute(
                "SELECT * FROM accounts WHERE account_id = ?", (account_id,)
            ).fetchone()
            if account is None:
                raise KeyError(account_id)
            rows = connection.execute(
                """
                SELECT * FROM payments
                WHERE from_account_id = ?
                ORDER BY created_at DESC
                """,
                (account_id,),
            ).fetchall()
        payments = [self._payment_from_row(row) for row in rows]
        return {
            "account_id": account_id,
            "payments": payments,
            "settled_cents": sum(
                item.amount_cents for item in payments if item.state == "settled"
            ),
            "exception_cents": sum(
                item.amount_cents for item in payments if item.state == "exception"
            ),
            "legacy_settled_cents": sum(
                item.amount_cents
                for item in payments
                if item.state == "settled" and item.source_system == "teller-import"
            ),
        }

    def teller_import_batches(self) -> list[dict[str, Any]]:
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT * FROM teller_import_batches ORDER BY imported_at"
            ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def _payment_from_row(row: Any) -> PaymentRecord:
        return PaymentRecord(
            payment_id=row["payment_id"],
            idempotency_key=row["idempotency_key"],
            request_hash=row["request_hash"],
            from_account_id=row["from_account_id"],
            beneficiary_name=row["beneficiary_name"],
            beneficiary_account_masked=row["beneficiary_account_masked"],
            amount_cents=row["amount_cents"],
            currency=row["currency"],
            memo_display=row["memo_display"],
            simulation=row["simulation"],
            state=row["state"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            failure_reason=row["failure_reason"],
            source_system=row["source_system"],
            legacy_reference=row["legacy_reference"],
            schema_rev=row["schema_rev"],
        )
