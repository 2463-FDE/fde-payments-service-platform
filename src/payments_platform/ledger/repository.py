from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from payments_platform.ledger.models import JournalEntry, JournalLine
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import append_outbox, connect, ensure_outbox


class LedgerRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        with connect(self.path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS journal_entries (
                    journal_id TEXT PRIMARY KEY,
                    payment_id TEXT NOT NULL UNIQUE,
                    source_event_id TEXT NOT NULL UNIQUE,
                    currency TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS journal_lines (
                    line_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    journal_id TEXT NOT NULL REFERENCES journal_entries(journal_id),
                    account_code TEXT NOT NULL,
                    direction TEXT NOT NULL CHECK(direction IN ('debit', 'credit')),
                    amount_cents INTEGER NOT NULL CHECK(amount_cents > 0)
                );
                """
            )
            ensure_outbox(connection)

    def post(
        self,
        *,
        payment_id: str,
        source_event_id: str,
        from_account_id: str,
        amount_cents: int,
        currency: str,
        trace_id: str,
        simulation: str,
    ) -> tuple[JournalEntry, bool]:
        with connect(self.path) as connection:
            existing = connection.execute(
                "SELECT * FROM journal_entries WHERE payment_id = ?", (payment_id,)
            ).fetchone()
            if existing is not None:
                return self._entry_from_row(connection, existing), True

            journal_id = f"jrnl_{uuid.uuid4().hex[:16]}"
            created_at = utc_now()
            connection.execute(
                """
                INSERT INTO journal_entries
                    (journal_id, payment_id, source_event_id, currency, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (journal_id, payment_id, source_event_id, currency, created_at),
            )
            connection.executemany(
                """
                INSERT INTO journal_lines
                    (journal_id, account_code, direction, amount_cents)
                VALUES (?, ?, ?, ?)
                """,
                (
                    (
                        journal_id,
                        f"CUSTOMER_DEPOSIT_LIABILITY:{from_account_id}",
                        "debit",
                        amount_cents,
                    ),
                    (journal_id, "OUTBOUND_CLEARING_PAYABLE", "credit", amount_cents),
                ),
            )
            append_outbox(
                connection,
                event_id=f"ledger-posted:{payment_id}",
                topic="ledger.posted.v1",
                event_key=payment_id,
                payload={
                    "paymentId": payment_id,
                    "journalId": journal_id,
                    "amountCents": amount_cents,
                    "currency": currency,
                    "simulation": simulation,
                },
                metadata={"traceId": trace_id, "schemaVersion": 1},
            )
            row = connection.execute(
                "SELECT * FROM journal_entries WHERE journal_id = ?", (journal_id,)
            ).fetchone()
        if row is None:
            raise RuntimeError("Journal write did not persist.")
        with connect(self.path) as connection:
            return self._entry_from_row(connection, row), False

    def get_for_payment(self, payment_id: str) -> JournalEntry | None:
        with connect(self.path) as connection:
            row = connection.execute(
                "SELECT * FROM journal_entries WHERE payment_id = ?", (payment_id,)
            ).fetchone()
            return self._entry_from_row(connection, row) if row is not None else None

    def list(self, limit: int = 100) -> list[JournalEntry]:
        with connect(self.path) as connection:
            rows = connection.execute(
                "SELECT * FROM journal_entries ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [self._entry_from_row(connection, row) for row in rows]

    @staticmethod
    def _entry_from_row(connection: Any, row: Any) -> JournalEntry:
        lines = connection.execute(
            """
            SELECT account_code, direction, amount_cents
            FROM journal_lines
            WHERE journal_id = ?
            ORDER BY line_id
            """,
            (row["journal_id"],),
        ).fetchall()
        return JournalEntry(
            journal_id=row["journal_id"],
            payment_id=row["payment_id"],
            source_event_id=row["source_event_id"],
            currency=row["currency"],
            created_at=row["created_at"],
            lines=tuple(
                JournalLine(
                    account_code=line["account_code"],
                    direction=line["direction"],
                    amount_cents=line["amount_cents"],
                )
                for line in lines
            ),
        )
