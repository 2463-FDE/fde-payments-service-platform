from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from payments_platform import __version__
from payments_platform.config import Settings
from payments_platform.observability import configure_logging
from payments_platform.reconciliation.models import ReconciliationItem
from payments_platform.reconciliation.repository import ReconciliationRepository
from payments_platform.reconciliation.service import ReconciliationService
from payments_platform.shared.bus_client import BusClient
from payments_platform.shared.service_app import add_trace_middleware, internal_token_guard
from payments_platform.shared.worker import ServiceWorker


class ResolveRequest(BaseModel):
    note: str = Field(min_length=8, max_length=240)
    resolved_by: str = Field(min_length=2, max_length=60)


def reconciliation_to_dict(record: ReconciliationItem | None) -> dict[str, Any] | None:
    if record is None:
        return None
    return {
        "reconciliationId": record.reconciliation_id,
        "paymentId": record.payment_id,
        "journalId": record.journal_id,
        "clearingReference": record.clearing_reference,
        "expectedCents": record.expected_cents,
        "clearingCents": record.clearing_cents,
        "differenceCents": record.difference_cents,
        "currency": record.currency,
        "state": record.state,
        "reason": record.reason,
        "resolutionNoteDisplay": record.resolution_note_display,
        "createdAt": record.created_at,
        "updatedAt": record.updated_at,
    }


def create_reconciliation_app(
    settings: Settings | None = None, *, bus_http: httpx.Client | None = None
) -> FastAPI:
    configure_logging()
    active = settings or Settings.from_env()
    active.data_dir.mkdir(parents=True, exist_ok=True)

    repository = ReconciliationRepository(active.reconciliation_db)
    repository.initialize()
    service = ReconciliationService(repository)

    bus = BusClient(
        bus_http or httpx.Client(base_url=active.bus_url, timeout=5),
        internal_token=active.internal_token,
    )
    worker = ServiceWorker(
        service_name="reconciliation",
        consumer="reconciliation",
        outbox_db=active.reconciliation_db,
        bus=bus,
        handlers={"ledger.posted.v1": service.handle_ledger_posted},
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if active.worker_enabled:
            worker.start(active.worker_interval_seconds)
        yield
        worker.stop()

    app = FastAPI(
        title="Morrowfield Reconciliation Service",
        version=__version__,
        description=(
            "Owns clearing comparison and exception workflow. Consumes "
            "ledger.posted.v1 from the local event-bus fixture. All records are synthetic."
        ),
        lifespan=lifespan,
    )
    app.state.worker = worker
    add_trace_middleware(app, active, "reconciliation")
    guard = internal_token_guard(active)

    @app.get("/internal/v1/health")
    def health() -> dict[str, Any]:
        return {
            "service": "reconciliation",
            "version": __version__,
            "contract": "reconciliation-internal-v1",
            "mode": "synthetic-local-only",
            "store": str(active.reconciliation_db),
        }

    @app.get("/internal/v1/items")
    def list_items(limit: int = 100, _: None = Depends(guard)) -> list[dict[str, Any] | None]:
        return [
            reconciliation_to_dict(item) for item in repository.list(limit=min(limit, 500))
        ]

    @app.get("/internal/v1/items/by-payment/{payment_id}")
    def item_for_payment(payment_id: str, _: None = Depends(guard)) -> dict[str, Any]:
        return {"reconciliation": reconciliation_to_dict(repository.get_for_payment(payment_id))}

    @app.post("/internal/v1/items/{reconciliation_id}/resolve")
    def resolve(
        reconciliation_id: str, request: ResolveRequest, _: None = Depends(guard)
    ) -> dict[str, Any] | None:
        # The gateway enforces the analyst role at the public boundary and
        # forwards who resolved it; this service owns the state transition.
        try:
            item = service.resolve(reconciliation_id, request.note)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Item not found."
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        return reconciliation_to_dict(item)

    @app.post("/internal/v1/worker/drain")
    def drain(_: None = Depends(guard)) -> dict[str, int]:
        return worker.drain().to_dict()

    return app
