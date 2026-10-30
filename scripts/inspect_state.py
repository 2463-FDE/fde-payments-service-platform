from __future__ import annotations

from dataclasses import asdict

from payments_platform.bus.store import BusStore
from payments_platform.config import Settings
from payments_platform.ledger.repository import LedgerRepository
from payments_platform.payments.repository import PaymentRepository
from payments_platform.reconciliation.repository import ReconciliationRepository


def main() -> None:
    """Offline inspection of every service-owned store. Read-only."""
    settings = Settings.from_env()
    print("Payments")
    payment_repository = PaymentRepository(settings.payment_db)
    if settings.payment_db.exists():
        for payment in payment_repository.list():
            print(asdict(payment))
    print("\nBus events (aggregated delivery state)")
    if settings.event_db.exists():
        bus = BusStore(settings.event_db)
        for event in reversed(bus.list_events()):
            print(event)
    print("\nJournal entries")
    if settings.ledger_db.exists():
        for entry in LedgerRepository(settings.ledger_db).list():
            print(asdict(entry))
    print("\nReconciliation")
    if settings.reconciliation_db.exists():
        for item in ReconciliationRepository(settings.reconciliation_db).list():
            print(asdict(item))


if __name__ == "__main__":
    main()
