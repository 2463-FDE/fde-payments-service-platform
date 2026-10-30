from __future__ import annotations

from payments_platform.events.models import StoredEvent
from payments_platform.reconciliation.repository import ReconciliationRepository
from payments_platform.shared.text import escape_display_text


class ReconciliationService:
    def __init__(self, repository: ReconciliationRepository) -> None:
        self.repository = repository

    def handle_ledger_posted(self, event: StoredEvent) -> str:
        item, duplicate = self.repository.reconcile(
            payment_id=str(event.payload["paymentId"]),
            journal_id=str(event.payload["journalId"]),
            expected_cents=int(event.payload["amountCents"]),
            currency=str(event.payload["currency"]),
            simulation=str(event.payload.get("simulation", "standard")),
            trace_id=str(event.metadata.get("traceId", "")),
        )
        if duplicate:
            return "duplicate-ledger-event-ignored"
        return "clearing-matched" if item.state == "matched" else "exception-opened"

    def resolve(self, reconciliation_id: str, note: str):
        return self.repository.resolve(reconciliation_id, escape_display_text(note))
