from __future__ import annotations

from dataclasses import dataclass

from payments_platform.change_briefs import ChangeBriefCatalog
from payments_platform.config import Settings
from payments_platform.events.pump import EventPump, PlatformCycle
from payments_platform.events.relay import OutboxRelay
from payments_platform.events.store import EventStore
from payments_platform.ledger.repository import LedgerRepository
from payments_platform.ledger.service import LedgerService
from payments_platform.payments.repository import PaymentRepository
from payments_platform.payments.service import PaymentService
from payments_platform.reconciliation.repository import ReconciliationRepository
from payments_platform.reconciliation.service import ReconciliationService


@dataclass(frozen=True)
class PlatformRuntime:
    settings: Settings
    payments: PaymentService
    payment_repository: PaymentRepository
    ledger: LedgerService
    ledger_repository: LedgerRepository
    reconciliation: ReconciliationService
    reconciliation_repository: ReconciliationRepository
    events: EventStore
    cycle: PlatformCycle
    change_briefs: ChangeBriefCatalog

    @classmethod
    def create(cls, settings: Settings) -> PlatformRuntime:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        payment_repository = PaymentRepository(settings.payment_db)
        ledger_repository = LedgerRepository(settings.ledger_db)
        reconciliation_repository = ReconciliationRepository(settings.reconciliation_db)
        event_store = EventStore(settings.event_db, max_attempts=settings.max_event_attempts)

        payment_repository.initialize()
        ledger_repository.initialize()
        reconciliation_repository.initialize()
        event_store.initialize()

        payments = PaymentService(payment_repository)
        ledger = LedgerService(ledger_repository)
        reconciliation = ReconciliationService(reconciliation_repository)

        handlers = {
            "payment.created.v1": ("ledger", ledger.handle_payment_created),
            "ledger.posted.v1": ("reconciliation", reconciliation.handle_ledger_posted),
            "reconciliation.matched.v1": ("payment-projection", payments.apply_projection),
            "reconciliation.exception.v1": ("payment-projection", payments.apply_projection),
        }
        relay = OutboxRelay(
            event_store,
            {
                "payment": settings.payment_db,
                "ledger": settings.ledger_db,
                "reconciliation": settings.reconciliation_db,
            },
        )
        cycle = PlatformCycle(relay, EventPump(event_store, handlers))
        return cls(
            settings=settings,
            payments=payments,
            payment_repository=payment_repository,
            ledger=ledger,
            ledger_repository=ledger_repository,
            reconciliation=reconciliation,
            reconciliation_repository=reconciliation_repository,
            events=event_store,
            cycle=cycle,
            change_briefs=ChangeBriefCatalog(),
        )
