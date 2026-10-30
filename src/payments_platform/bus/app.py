from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from payments_platform import __version__
from payments_platform.bus.store import BusStore, LeaseLostError
from payments_platform.config import Settings
from payments_platform.observability import configure_logging, log_event

# One place defines which consumer sees which topics. Services own their
# consumer names; the fixture owns fan-out, leases, attempts and dead letters.
SUBSCRIPTIONS: dict[str, tuple[str, ...]] = {
    "ledger": ("payment.created.v1",),
    "reconciliation": ("ledger.posted.v1",),
    "payment-projection": (
        "ledger.posted.v1",
        "reconciliation.matched.v1",
        "reconciliation.exception.v1",
    ),
}


class PublishRequest(BaseModel):
    event_id: str = Field(min_length=4, max_length=120)
    topic: str = Field(min_length=4, max_length=80)
    event_key: str = Field(min_length=1, max_length=120)
    payload: dict[str, Any]
    metadata: dict[str, Any]
    producer: str = Field(min_length=2, max_length=60)


class PollRequest(BaseModel):
    limit: int = Field(default=1, ge=1, le=25)
    lease_seconds: int | None = Field(default=None, ge=1, le=600)


class AckRequest(BaseModel):
    delivery_id: int
    lease_id: str = Field(min_length=8, max_length=64)
    result: str = Field(min_length=1, max_length=120)


class NackRequest(BaseModel):
    delivery_id: int
    lease_id: str = Field(min_length=8, max_length=64)
    error: str = Field(min_length=1, max_length=500)


class ReplayRequest(BaseModel):
    requested_by: str = Field(min_length=2, max_length=60)


def create_bus_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    active = settings or Settings.from_env()
    active.data_dir.mkdir(parents=True, exist_ok=True)
    store = BusStore(
        active.event_db,
        max_attempts=active.max_event_attempts,
        lease_seconds=active.bus_lease_seconds,
    )
    store.initialize(SUBSCRIPTIONS)

    app = FastAPI(
        title="Morrowfield Event Bus Fixture",
        version=__version__,
        description=(
            "SQLite-backed local event fixture with HTTP publish/poll/ack. "
            "Deliberately not Kafka; all records are synthetic."
        ),
    )
    app.state.store = store

    def require_internal_token(
        token: Annotated[str | None, Header(alias="X-Internal-Token")] = None,
    ) -> None:
        # Teaching debt: one shared static token for every internal caller.
        # Week 9 replaces this with real service identity.
        if token != active.internal_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Internal callers must send the local fixture token.",
            )

    @app.get("/bus/v1/health")
    def health() -> dict[str, Any]:
        return {
            "service": "event-bus-fixture",
            "version": __version__,
            "transport": "sqlite-fixture-not-kafka",
            "mode": "synthetic-local-only",
            "store": str(store.path),
        }

    @app.post("/bus/v1/events", status_code=status.HTTP_201_CREATED)
    def publish(request: PublishRequest, _: None = Depends(require_internal_token)):
        accepted = store.publish(
            event_id=request.event_id,
            topic=request.topic,
            event_key=request.event_key,
            payload=request.payload,
            metadata=request.metadata,
            producer=request.producer,
        )
        if not accepted:
            return {"accepted": False, "duplicate": True, "eventId": request.event_id}
        log_event(
            "bus_event_published",
            eventId=request.event_id,
            topic=request.topic,
            producer=request.producer,
        )
        return {"accepted": True, "duplicate": False, "eventId": request.event_id}

    @app.post("/bus/v1/consumers/{consumer}/poll")
    def poll(
        consumer: str, request: PollRequest, _: None = Depends(require_internal_token)
    ) -> dict[str, Any]:
        deliveries = store.poll(
            consumer, limit=request.limit, lease_seconds=request.lease_seconds
        )
        return {"consumer": consumer, "deliveries": deliveries}

    @app.post("/bus/v1/consumers/{consumer}/ack")
    def ack(
        consumer: str, request: AckRequest, _: None = Depends(require_internal_token)
    ) -> dict[str, Any]:
        try:
            store.ack(consumer, request.delivery_id, request.lease_id, request.result)
        except LeaseLostError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found."
            ) from exc
        return {"acknowledged": True}

    @app.post("/bus/v1/consumers/{consumer}/nack")
    def nack(
        consumer: str, request: NackRequest, _: None = Depends(require_internal_token)
    ) -> dict[str, Any]:
        try:
            outcome = store.nack(
                consumer, request.delivery_id, request.lease_id, request.error
            )
        except LeaseLostError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found."
            ) from exc
        log_event(
            "bus_event_nacked",
            consumer=consumer,
            deliveryId=request.delivery_id,
            outcome=outcome,
            error=request.error,
        )
        return {"status": outcome}

    @app.get("/bus/v1/events")
    def list_events(
        event_key: str | None = None,
        limit: int = 200,
        _: None = Depends(require_internal_token),
    ) -> list[dict[str, Any]]:
        return store.list_events(event_key=event_key, limit=min(limit, 500))

    @app.get("/bus/v1/events/{event_id}")
    def get_event(event_id: str, _: None = Depends(require_internal_token)) -> dict[str, Any]:
        matches = [
            item for item in store.list_events(limit=10_000) if item["eventId"] == event_id
        ]
        if not matches:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
        return matches[0]

    @app.post("/bus/v1/events/{event_id}/replay", status_code=status.HTTP_201_CREATED)
    def replay(
        event_id: str, request: ReplayRequest, _: None = Depends(require_internal_token)
    ) -> dict[str, Any]:
        try:
            clone = store.replay(event_id, requested_by=request.requested_by)
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
            ) from exc
        return {
            "eventId": clone.event_id,
            "topic": clone.topic,
            "eventKey": clone.event_key,
            "replayOf": event_id,
        }

    @app.post("/bus/v1/leases/expire")
    def expire_leases(
        consumer: str | None = None, _: None = Depends(require_internal_token)
    ) -> dict[str, Any]:
        # Fixture control for rehearsing duplicate delivery; it never deletes work.
        expired = store.force_expire_leases(consumer)
        log_event("bus_leases_force_expired", consumer=consumer or "all", expired=expired)
        return {"expired": expired}

    @app.get("/bus/v1/stats")
    def stats(_: None = Depends(require_internal_token)) -> dict[str, Any]:
        return store.stats()

    @app.get("/bus/v1/stats/legacy")
    def legacy_stats(_: None = Depends(require_internal_token)) -> dict[str, int]:
        return store.legacy_status_counts()

    return app
