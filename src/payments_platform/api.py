from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Annotated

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
from payments_platform.runtime import PlatformRuntime
from payments_platform.security import (
    READ_ROLES,
    DemoRole,
    is_local_origin,
    parse_role,
    require_role,
)


class ResolutionRequest(BaseModel):
    note: str = Field(min_length=8, max_length=240)


def _money(cents: int, currency: str = "USD") -> dict[str, object]:
    return {"cents": cents, "currency": currency, "display": f"${cents / 100:,.2f}"}


def _payment(record, *, replayed: bool = False) -> dict[str, object]:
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
    }


def _account(record) -> dict[str, object]:
    return {
        "accountId": record.account_id,
        "displayName": record.display_name,
        "customerName": record.customer_name,
        "available": _money(record.available_cents, record.currency),
        "status": record.status,
    }


def _event(record) -> dict[str, object]:
    return {
        "eventId": record.event_id,
        "topic": record.topic,
        "eventKey": record.event_key,
        "payload": record.payload,
        "metadata": record.metadata,
        "status": record.status,
        "attempts": record.attempts,
        "createdAt": record.created_at,
        "lastError": record.last_error,
    }


def _journal(record) -> dict[str, object] | None:
    if record is None:
        return None
    return {
        "journalId": record.journal_id,
        "paymentId": record.payment_id,
        "sourceEventId": record.source_event_id,
        "currency": record.currency,
        "createdAt": record.created_at,
        "debit": _money(record.debit_cents, record.currency),
        "credit": _money(record.credit_cents, record.currency),
        "balanced": record.debit_cents == record.credit_cents,
        "lines": [
            {
                "accountCode": line.account_code,
                "direction": line.direction,
                "amount": _money(line.amount_cents, record.currency),
            }
            for line in record.lines
        ],
    }


def _reconciliation(record) -> dict[str, object] | None:
    if record is None:
        return None
    return {
        "reconciliationId": record.reconciliation_id,
        "paymentId": record.payment_id,
        "journalId": record.journal_id,
        "clearingReference": record.clearing_reference,
        "expected": _money(record.expected_cents, record.currency),
        "clearing": _money(record.clearing_cents, record.currency),
        "difference": _money(record.difference_cents, record.currency),
        "state": record.state,
        "reason": record.reason,
        "resolutionNoteDisplay": record.resolution_note_display,
        "createdAt": record.created_at,
        "updatedAt": record.updated_at,
    }


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    active_settings = settings or Settings.from_env()
    runtime = PlatformRuntime.create(active_settings)
    app = FastAPI(
        title="Morrowfield Payment Control API",
        version=__version__,
        description=(
            "Fictional local-first payment initiation, ledger, and reconciliation API. "
            "All records and identities are synthetic."
        ),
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

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {
            "application": "Morrowfield Payment Control",
            "version": __version__,
            "mode": "synthetic-local-only",
            "eventTransport": "sqlite-fixture-not-kafka",
            "externalEgress": "denied-by-client-csp-and-local-origin-boundary",
            "dataDirectory": str(active_settings.data_dir),
        }

    @app.get("/api/bootstrap")
    def bootstrap(role: DemoRole = Depends(read_role)) -> dict[str, object]:
        payments = runtime.payment_repository.list()
        reconciliations = runtime.reconciliation_repository.list()
        return {
            "fictional": True,
            "product": "Morrowfield Payment Control",
            "bank": "Morrowfield Regional Bank",
            "role": role.value,
            "roles": [item.value for item in DemoRole],
            "accounts": [_account(item) for item in runtime.payment_repository.accounts()],
            "payments": [_payment(item) for item in payments],
            "exceptions": [
                _reconciliation(item)
                for item in reconciliations
                if item.state in {"exception", "resolved"}
            ],
            "eventStats": runtime.events.stats(),
            "changeBriefs": runtime.change_briefs.list(),
        }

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
            background_tasks.add_task(runtime.cycle.run)
        response_status = status.HTTP_200_OK if replayed else status.HTTP_201_CREATED
        return JSONResponse(
            status_code=response_status,
            content=_payment(payment, replayed=replayed),
        )

    @app.post("/api/operations/cycle")
    def run_cycle(role: DemoRole = Depends(parse_role)) -> dict[str, object]:
        require_role(role, {DemoRole.OPERATOR})
        return asdict(runtime.cycle.run())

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
        payment_events = reversed(runtime.events.list(event_key=payment_id))
        return {
            "payment": _payment(payment),
            "events": [_event(item) for item in payment_events],
            "journal": _journal(runtime.ledger_repository.get_for_payment(payment_id)),
            "reconciliation": _reconciliation(
                runtime.reconciliation_repository.get_for_payment(payment_id)
            ),
        }

    @app.get("/api/events")
    def events(role: DemoRole = Depends(read_role)) -> list[dict[str, object]]:
        del role
        return [_event(item) for item in runtime.events.list()]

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
            replay = runtime.events.clone_for_replay(event_id, requested_by=role.value)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            ) from exc
        result = runtime.cycle.run()
        return {"event": _event(replay), "cycle": asdict(result)}

    @app.get("/api/ledger/entries")
    def ledger_entries(role: DemoRole = Depends(read_role)) -> list[dict[str, object] | None]:
        del role
        return [_journal(item) for item in runtime.ledger_repository.list()]

    @app.get("/api/reconciliation/items")
    def reconciliation_items(
        role: DemoRole = Depends(read_role),
    ) -> list[dict[str, object] | None]:
        del role
        return [_reconciliation(item) for item in runtime.reconciliation_repository.list()]

    @app.post("/api/reconciliation/{reconciliation_id}/resolve")
    def resolve_reconciliation(
        reconciliation_id: str,
        payload: ResolutionRequest,
        role: DemoRole = Depends(parse_role),
    ) -> dict[str, object] | None:
        require_role(role, {DemoRole.RECONCILIATION_ANALYST})
        try:
            item = runtime.reconciliation.resolve(reconciliation_id, payload.note)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Item not found.",
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        return _reconciliation(item)

    @app.get("/api/change-briefs")
    def change_briefs(role: DemoRole = Depends(read_role)) -> list[dict[str, object]]:
        del role
        return runtime.change_briefs.list()

    @app.get("/api/metrics")
    def local_metrics(role: DemoRole = Depends(read_role)) -> dict[str, object]:
        del role
        payments = runtime.payment_repository.list(limit=500)
        reconciliation_items = runtime.reconciliation_repository.list(limit=500)
        return {
            "scope": "deterministic-local-fixture",
            "notOpenTelemetry": True,
            "paymentCount": len(payments),
            "openExceptionCount": sum(item.state == "exception" for item in reconciliation_items),
            "eventStatus": runtime.events.stats(),
        }

    dist = Path(__file__).resolve().parents[2] / "apps" / "web" / "dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")

    return app
