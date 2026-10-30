from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import Depends, FastAPI

from payments_platform import __version__
from payments_platform.config import Settings
from payments_platform.ledger.models import JournalEntry
from payments_platform.ledger.repository import LedgerRepository
from payments_platform.ledger.service import LedgerService
from payments_platform.observability import configure_logging
from payments_platform.shared.bus_client import BusClient
from payments_platform.shared.service_app import add_trace_middleware, internal_token_guard
from payments_platform.shared.worker import ServiceWorker


def journal_to_dict(record: JournalEntry | None) -> dict[str, Any] | None:
    if record is None:
        return None
    debit = sum(line.amount_cents for line in record.lines if line.direction == "debit")
    credit = sum(line.amount_cents for line in record.lines if line.direction == "credit")
    return {
        "journalId": record.journal_id,
        "paymentId": record.payment_id,
        "sourceEventId": record.source_event_id,
        "currency": record.currency,
        "createdAt": record.created_at,
        "debitCents": debit,
        "creditCents": credit,
        "balanced": debit == credit,
        "lines": [
            {
                "accountCode": line.account_code,
                "direction": line.direction,
                "amountCents": line.amount_cents,
            }
            for line in record.lines
        ],
    }


def create_ledger_app(
    settings: Settings | None = None, *, bus_http: httpx.Client | None = None
) -> FastAPI:
    configure_logging()
    active = settings or Settings.from_env()
    active.data_dir.mkdir(parents=True, exist_ok=True)

    repository = LedgerRepository(active.ledger_db)
    repository.initialize()
    service = LedgerService(repository)

    bus = BusClient(
        bus_http or httpx.Client(base_url=active.bus_url, timeout=5),
        internal_token=active.internal_token,
    )
    worker = ServiceWorker(
        service_name="ledger",
        consumer="ledger",
        outbox_db=active.ledger_db,
        bus=bus,
        handlers={"payment.created.v1": service.handle_payment_created},
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if active.worker_enabled:
            worker.start(active.worker_interval_seconds)
        yield
        worker.stop()

    app = FastAPI(
        title="Morrowfield Ledger Service",
        version=__version__,
        description=(
            "Owns the journal store. Consumes payment.created.v1 from the local "
            "event-bus fixture and emits ledger.posted.v1. All records are synthetic."
        ),
        lifespan=lifespan,
    )
    app.state.worker = worker
    add_trace_middleware(app, active, "ledger")
    guard = internal_token_guard(active)

    @app.get("/internal/v1/health")
    def health() -> dict[str, Any]:
        return {
            "service": "ledger",
            "version": __version__,
            "contract": "ledger-internal-v1",
            "mode": "synthetic-local-only",
            "store": str(active.ledger_db),
        }

    @app.get("/internal/v1/journal-entries")
    def list_entries(
        limit: int = 100, _: None = Depends(guard)
    ) -> list[dict[str, Any] | None]:
        return [journal_to_dict(item) for item in repository.list(limit=min(limit, 500))]

    @app.get("/internal/v1/journal-entries/by-payment/{payment_id}")
    def entry_for_payment(payment_id: str, _: None = Depends(guard)) -> dict[str, Any]:
        return {"journal": journal_to_dict(repository.get_for_payment(payment_id))}

    @app.post("/internal/v1/worker/drain")
    def drain(_: None = Depends(guard)) -> dict[str, int]:
        return worker.drain().to_dict()

    return app
