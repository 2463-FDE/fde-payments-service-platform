from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from payments_platform import __version__
from payments_platform.config import Settings
from payments_platform.observability import (
    TRACE_ID,
    configure_logging,
    log_event,
    monotonic_ms,
    trace_id_from,
)
from payments_platform.payments.models import PaymentCreate
from payments_platform.payments.repository import AccountUnavailableError, InsufficientFundsError
from payments_platform.payments.service import IdempotencyConflictError
from payments_platform.runtime import GatewayRuntime
from payments_platform.security import (
    READ_ROLES,
    DemoRole,
    is_local_origin,
    parse_role,
    require_role,
)
from payments_platform.shared.bus_client import BusRequestError, BusUnavailableError
from payments_platform.shared.service_client import (
    ServiceRequestError,
    ServiceUnavailableError,
)


class ResolutionRequest(BaseModel):
    note: str = Field(min_length=8, max_length=240)


def _money(cents: int, currency: str = "USD") -> dict[str, object]:
    return {"cents": cents, "currency": currency, "display": f"${cents / 100:,.2f}"}


def _payment(record, *, replayed: bool = False) -> dict[str, object]:
    # Frozen public v1 payment shape; only additive changes are allowed.
    return {
        "paymentId": record.payment_id,
        "idempotencyKey": record.idempotency_key,
        "fromAccountId": record.from_account_id,
        "beneficiaryName": record.beneficiary_name,
        "beneficiaryAccountMasked": record.beneficiary_account_masked,
        "amount": _money(record.amount_cents, record.currency),
        "memoDisplay": record.memo_display,
        "simulation": record.simulation,
        "state": record.state,
        "failureReason": record.failure_reason,
        "createdAt": record.created_at,
        "updatedAt": record.updated_at,
        "idempotentReplay": replayed,
        # Additive fields only: v1 clients that predate the teller import
        # ignore them, and the frozen keys above never change.
        "sourceSystem": record.source_system,
        "legacyReference": record.legacy_reference,
        "schemaRev": record.schema_rev,
    }


def _account(record) -> dict[str, object]:
    return {
        "accountId": record.account_id,
        "displayName": record.display_name,
        "customerName": record.customer_name,
        "available": _money(record.available_cents, record.currency),
        "status": record.status,
    }


def _journal_v1(journal: dict[str, Any] | None) -> dict[str, object] | None:
    """Map the ledger service's internal v1 shape to the frozen public shape."""
    if journal is None:
        return None
    currency = str(journal["currency"])
    return {
        "journalId": journal["journalId"],
        "paymentId": journal["paymentId"],
        "sourceEventId": journal["sourceEventId"],
        "currency": currency,
        "createdAt": journal["createdAt"],
        "debit": _money(int(journal["debitCents"]), currency),
        "credit": _money(int(journal["creditCents"]), currency),
        "balanced": journal["balanced"],
        "lines": [
            {
                "accountCode": line["accountCode"],
                "direction": line["direction"],
                "amount": _money(int(line["amountCents"]), currency),
            }
            for line in journal["lines"]
        ],
    }


def _reconciliation_v1(item: dict[str, Any] | None) -> dict[str, object] | None:
    if item is None:
        return None
    currency = str(item["currency"])
    return {
        "reconciliationId": item["reconciliationId"],
        "paymentId": item["paymentId"],
        "journalId": item["journalId"],
        "clearingReference": item["clearingReference"],
        "expected": _money(int(item["expectedCents"]), currency),
        "clearing": _money(int(item["clearingCents"]), currency),
        "difference": _money(int(item["differenceCents"]), currency),
        "state": item["state"],
        "reason": item["reason"],
        "resolutionNoteDisplay": item["resolutionNoteDisplay"],
        "createdAt": item["createdAt"],
        "updatedAt": item["updatedAt"],
    }


def create_app(
    settings: Settings | None = None,
    *,
    bus_http: httpx.Client | None = None,
    ledger_http: httpx.Client | None = None,
    reconciliation_http: httpx.Client | None = None,
) -> FastAPI:
    configure_logging()
    active_settings = settings or Settings.from_env()
    runtime = GatewayRuntime.create(
        active_settings,
        bus_http=bus_http,
        ledger_http=ledger_http,
        reconciliation_http=reconciliation_http,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if active_settings.worker_enabled:
            runtime.worker.start(active_settings.worker_interval_seconds)
        yield
        runtime.worker.stop()

    app = FastAPI(
        title="Morrowfield Payment Control API",
        version=__version__,
        description=(
            "Fictional local-first payment gateway in front of the ledger, "
            "reconciliation and event-bus fixture processes. "
            "All records and identities are synthetic."
        ),
        lifespan=lifespan,
    )
    app.state.runtime = runtime

    @app.middleware("http")
    async def local_boundary_and_trace(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and not is_local_origin(origin):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Only task-owned local origins are allowed."},
            )
        trace_id = trace_id_from(request.headers.get("x-trace-id"))
        token = TRACE_ID.set(trace_id)
        started = monotonic_ms()
        try:
            response = await call_next(request)
            elapsed = round(monotonic_ms() - started, 2)
            response.headers["X-Trace-Id"] = trace_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
                "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
            )
            if active_settings.trace_log:
                log_event(
                    "http_request",
                    method=request.method,
                    path=request.url.path,
                    status=response.status_code,
                    durationMs=elapsed,
                )
            return response
        finally:
            TRACE_ID.reset(token)

    def read_role(role: DemoRole = Depends(parse_role)) -> DemoRole:
        return require_role(role, READ_ROLES)

    def _service_statuses() -> dict[str, dict[str, object]]:
        statuses: dict[str, dict[str, object]] = {
            "payment-gateway": {"status": "up", "detail": "this process"},
        }
        try:
            runtime.ledger.health()
            statuses["ledger"] = {"status": "up", "detail": "ledger-internal-v1"}
        except (ServiceUnavailableError, ServiceRequestError) as exc:
            statuses["ledger"] = {"status": "down", "detail": str(exc)}
        try:
            runtime.reconciliation.health()
            statuses["reconciliation"] = {"status": "up", "detail": "reconciliation-internal-v1"}
        except (ServiceUnavailableError, ServiceRequestError) as exc:
            statuses["reconciliation"] = {"status": "down", "detail": str(exc)}
        try:
            runtime.bus.health()
            statuses["event-bus"] = {"status": "up", "detail": "sqlite-fixture-not-kafka"}
        except (BusUnavailableError, BusRequestError) as exc:
            statuses["event-bus"] = {"status": "down", "detail": str(exc)}
        return statuses

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {
            "application": "Morrowfield Payment Control",
            "version": __version__,
            "mode": "synthetic-local-only",
            "eventTransport": "sqlite-fixture-not-kafka",
            "externalEgress": "denied-by-client-csp-and-local-origin-boundary",
            "dataDirectory": str(active_settings.data_dir),
            "topology": {
                "paymentGateway": "this process",
                "ledger": active_settings.ledger_url,
                "reconciliation": active_settings.reconciliation_url,
                "eventBus": active_settings.bus_url,
            },
        }

    @app.get("/api/platform/health")
    def platform_health(role: DemoRole = Depends(read_role)) -> dict[str, object]:
        del role
        services = _service_statuses()
        stats: dict[str, Any] | None = None
        if services["event-bus"]["status"] == "up":
            try:
                stats = runtime.bus.stats()
            except (BusUnavailableError, BusRequestError):
                stats = None
        return {
            "fictional": True,
            "services": services,
            "bus": stats,
            "degraded": sorted(
                name for name, item in services.items() if item["status"] != "up"
            ),
        }

    @app.get("/api/bootstrap")
    def bootstrap(role: DemoRole = Depends(read_role)) -> dict[str, object]:
        payments = runtime.payment_repository.list()
        degraded: list[str] = []
        exceptions: list[dict[str, object] | None] = []
        try:
            items = runtime.reconciliation.get("/internal/v1/items")
            exceptions = [
                _reconciliation_v1(item)
                for item in items
                if item and item["state"] in {"exception", "resolved"}
            ]
        except (ServiceUnavailableError, ServiceRequestError):
            degraded.append("reconciliation")
        try:
            event_stats = runtime.bus.legacy_stats()
        except (BusUnavailableError, BusRequestError):
            degraded.append("event-bus")
            event_stats = {}
        return {
            "fictional": True,
            "product": "Morrowfield Payment Control",
            "bank": "Morrowfield Regional Bank",
            "role": role.value,
            "roles": [item.value for item in DemoRole],
            "accounts": [_account(item) for item in runtime.payment_repository.accounts()],
            "payments": [_payment(item) for item in payments],
            "exceptions": exceptions,
            "eventStats": event_stats,
            "changeBriefs": runtime.change_briefs.list(),
            "degraded": degraded,
        }

    def _run_cycle_logged() -> None:
        try:
            runtime.run_platform_cycle()
        except Exception as exc:  # background completion must not crash the app
            log_event("cycle_error", error=str(exc))

    @app.post("/api/payments")
    def create_payment(
        payload: PaymentCreate,
        background_tasks: BackgroundTasks,
        idempotency_key: Annotated[
            str, Header(alias="Idempotency-Key", min_length=8, max_length=100)
        ],
        role: DemoRole = Depends(parse_role),
    ):
        require_role(role, {DemoRole.OPERATOR})
        try:
            payment, replayed = runtime.payments.create(payload, idempotency_key)
        except IdempotencyConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except (InsufficientFundsError, AccountUnavailableError) as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        if active_settings.auto_process and not replayed:
            background_tasks.add_task(_run_cycle_logged)
        response_status = status.HTTP_200_OK if replayed else status.HTTP_201_CREATED
        return JSONResponse(
            status_code=response_status,
            content=_payment(payment, replayed=replayed),
        )

    @app.post("/api/operations/cycle")
    def run_cycle(role: DemoRole = Depends(parse_role)) -> dict[str, object]:
        require_role(role, {DemoRole.OPERATOR})
        return runtime.run_platform_cycle().to_dict()

    @app.get("/api/payments/{payment_id}")
    def payment_detail(payment_id: str, role: DemoRole = Depends(read_role)) -> dict[str, object]:
        del role
        try:
            payment = runtime.payment_repository.get(payment_id)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found.",
            ) from exc
        dependencies: dict[str, str] = {}
        events: list[dict[str, Any]] = []
        try:
            events = list(reversed(runtime.bus.list_events(event_key=payment_id)))
            dependencies["event-bus"] = "up"
        except (BusUnavailableError, BusRequestError):
            dependencies["event-bus"] = "down"
        journal = None
        try:
            journal = _journal_v1(
                runtime.ledger.get(f"/internal/v1/journal-entries/by-payment/{payment_id}")[
                    "journal"
                ]
            )
            dependencies["ledger"] = "up"
        except (ServiceUnavailableError, ServiceRequestError):
            dependencies["ledger"] = "down"
        reconciliation = None
        try:
            reconciliation = _reconciliation_v1(
                runtime.reconciliation.get(f"/internal/v1/items/by-payment/{payment_id}")[
                    "reconciliation"
                ]
            )
            dependencies["reconciliation"] = "up"
        except (ServiceUnavailableError, ServiceRequestError):
            dependencies["reconciliation"] = "down"
        return {
            "payment": _payment(payment),
            "events": events,
            "journal": journal,
            "reconciliation": reconciliation,
            "dependencies": dependencies,
        }

    @app.get("/api/events")
    def events(role: DemoRole = Depends(read_role)) -> list[dict[str, object]]:
        del role
        try:
            return list(runtime.bus.list_events())
        except (BusUnavailableError, BusRequestError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The event-bus fixture is not reachable.",
            ) from exc

    @app.post("/api/events/{event_id}/replay")
    def replay_event(
        event_id: str,
        role: DemoRole = Depends(parse_role),
        confirmation: Annotated[str | None, Header(alias="X-Confirm-Replay")] = None,
    ) -> dict[str, object]:
        require_role(role, {DemoRole.OPERATOR})
        if confirmation != "replay-local-event":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Set X-Confirm-Replay to 'replay-local-event'.",
            )
        try:
            clone = runtime.bus.replay(event_id, requested_by=role.value)
            replayed = runtime.bus.get_event(str(clone["eventId"]))
        except BusRequestError as exc:
            if exc.status_code == status.HTTP_404_NOT_FOUND:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Event not found.",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="The event-bus fixture rejected the replay.",
            ) from exc
        except BusUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The event-bus fixture is not reachable.",
            ) from exc
        result = runtime.run_platform_cycle()
        return {"event": replayed, "cycle": result.to_dict()}

    @app.get("/api/ledger/entries")
    def ledger_entries(role: DemoRole = Depends(read_role)) -> list[dict[str, object] | None]:
        del role
        try:
            entries = runtime.ledger.get("/internal/v1/journal-entries")
        except (ServiceUnavailableError, ServiceRequestError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The ledger service is not reachable.",
            ) from exc
        return [_journal_v1(item) for item in entries]

    @app.get("/api/reconciliation/items")
    def reconciliation_items(
        role: DemoRole = Depends(read_role),
    ) -> list[dict[str, object] | None]:
        del role
        try:
            items = runtime.reconciliation.get("/internal/v1/items")
        except (ServiceUnavailableError, ServiceRequestError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The reconciliation service is not reachable.",
            ) from exc
        return [_reconciliation_v1(item) for item in items]

    @app.post("/api/reconciliation/{reconciliation_id}/resolve")
    def resolve_reconciliation(
        reconciliation_id: str,
        payload: ResolutionRequest,
        role: DemoRole = Depends(parse_role),
    ) -> dict[str, object] | None:
        require_role(role, {DemoRole.RECONCILIATION_ANALYST})
        try:
            item = runtime.reconciliation.post(
                f"/internal/v1/items/{reconciliation_id}/resolve",
                json={"note": payload.note, "resolved_by": role.value},
            )
        except ServiceUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The reconciliation service is not reachable.",
            ) from exc
        except ServiceRequestError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
        return _reconciliation_v1(item)

    @app.get("/api/accounts/{account_id}/statement")
    def account_statement(
        account_id: str, role: DemoRole = Depends(read_role)
    ) -> dict[str, object]:
        del role
        try:
            statement = runtime.payment_repository.statement(account_id)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Account not found.",
            ) from exc
        currency = "USD"
        return {
            "accountId": statement["account_id"],
            "entries": [_payment(item) for item in statement["payments"]],
            "totals": {
                "settled": _money(statement["settled_cents"], currency),
                "exception": _money(statement["exception_cents"], currency),
                "legacySettled": _money(statement["legacy_settled_cents"], currency),
            },
            "tellerImportBatches": runtime.payment_repository.teller_import_batches(),
        }

    @app.get("/api/change-briefs")
    def change_briefs(role: DemoRole = Depends(read_role)) -> list[dict[str, object]]:
        del role
        return runtime.change_briefs.list()

    @app.get("/api/metrics")
    def local_metrics(role: DemoRole = Depends(read_role)) -> dict[str, object]:
        del role
        payments = runtime.payment_repository.list(limit=500)
        degraded: list[str] = []
        open_exceptions = 0
        try:
            items = runtime.reconciliation.get("/internal/v1/items")
            open_exceptions = sum(item["state"] == "exception" for item in items if item)
        except (ServiceUnavailableError, ServiceRequestError):
            degraded.append("reconciliation")
        try:
            event_status = runtime.bus.legacy_stats()
        except (BusUnavailableError, BusRequestError):
            degraded.append("event-bus")
            event_status = {}
        return {
            "scope": "deterministic-local-fixture",
            "notOpenTelemetry": True,
            "paymentCount": len(payments),
            "openExceptionCount": open_exceptions,
            "eventStatus": event_status,
            "degraded": degraded,
        }

    dist = Path(__file__).resolve().parents[2] / "apps" / "web" / "dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")

    return app
