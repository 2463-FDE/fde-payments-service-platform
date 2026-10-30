from __future__ import annotations

from payments_platform.events.models import StoredEvent
from payments_platform.ledger.repository import LedgerRepository


class LedgerService:
    def __init__(self, repository: LedgerRepository) -> None:
        self.repository = repository

    def handle_payment_created(self, event: StoredEvent) -> str:
        simulation = str(event.payload.get("simulation", "standard"))
        if simulation == "ledger-timeout-once" and event.attempts == 1:
            raise TimeoutError("Synthetic ledger dependency timed out on the first attempt.")
        entry, duplicate = self.repository.post(
            payment_id=str(event.payload["paymentId"]),
            source_event_id=event.event_id,
            from_account_id=str(event.payload["fromAccountId"]),
            amount_cents=int(event.payload["amountCents"]),
            currency=str(event.payload["currency"]),
            trace_id=str(event.metadata.get("traceId", "")),
            simulation=simulation,
        )
        if entry.debit_cents != entry.credit_cents:
            raise RuntimeError("The journal entry is not balanced.")
        return "duplicate-payment-ignored" if duplicate else "balanced-journal-posted"
