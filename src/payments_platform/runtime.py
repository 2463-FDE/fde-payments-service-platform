from __future__ import annotations

from dataclasses import dataclass, field

import httpx

from payments_platform.change_briefs import ChangeBriefCatalog
from payments_platform.config import Settings
from payments_platform.payments.repository import PaymentRepository
from payments_platform.payments.service import PaymentService
from payments_platform.shared.bus_client import BusClient, BusUnavailableError
from payments_platform.shared.service_client import (
    InternalServiceClient,
    ServiceUnavailableError,
)
from payments_platform.shared.worker import ServiceWorker


@dataclass(frozen=True)
class PlatformCycleResult:
    relayed: int
    processed: int
    failed: int
    dead_lettered: int
    rounds: int
    degraded: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "relayed": self.relayed,
            "processed": self.processed,
            "failed": self.failed,
            "dead_lettered": self.dead_lettered,
            "rounds": self.rounds,
            "degraded": list(self.degraded),
        }


@dataclass(frozen=True)
class GatewayRuntime:
    """Composition root for the payment gateway process.

    The gateway owns only the payment store and the payment-projection
    consumer. Journals, reconciliation items and event state live in sibling
    processes and are reached over their versioned local HTTP contracts.
    """

    settings: Settings
    payments: PaymentService
    payment_repository: PaymentRepository
    worker: ServiceWorker
    bus: BusClient
    ledger: InternalServiceClient
    reconciliation: InternalServiceClient
    change_briefs: ChangeBriefCatalog = field(default_factory=ChangeBriefCatalog)

    @classmethod
    def create(
        cls,
        settings: Settings,
        *,
        bus_http: httpx.Client | None = None,
        ledger_http: httpx.Client | None = None,
        reconciliation_http: httpx.Client | None = None,
    ) -> GatewayRuntime:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        payment_repository = PaymentRepository(settings.payment_db)
        payment_repository.initialize()
        payments = PaymentService(payment_repository)

        bus = BusClient(
            bus_http or httpx.Client(base_url=settings.bus_url, timeout=5),
            internal_token=settings.internal_token,
        )
        ledger = InternalServiceClient(
            "ledger",
            ledger_http or httpx.Client(base_url=settings.ledger_url, timeout=5),
            internal_token=settings.internal_token,
        )
        reconciliation = InternalServiceClient(
            "reconciliation",
            reconciliation_http
            or httpx.Client(base_url=settings.reconciliation_url, timeout=5),
            internal_token=settings.internal_token,
        )
        worker = ServiceWorker(
            service_name="payment-gateway",
            consumer="payment-projection",
            outbox_db=settings.payment_db,
            bus=bus,
            handlers={
                "ledger.posted.v1": payments.apply_projection,
                "reconciliation.matched.v1": payments.apply_projection,
                "reconciliation.exception.v1": payments.apply_projection,
            },
        )
        return cls(
            settings=settings,
            payments=payments,
            payment_repository=payment_repository,
            worker=worker,
            bus=bus,
            ledger=ledger,
            reconciliation=reconciliation,
        )

    def run_platform_cycle(self, max_rounds: int = 8) -> PlatformCycleResult:
        """Drive one observable settlement cycle across the local processes.

        Each round relays the gateway outbox, asks the ledger and
        reconciliation services to drain their own outboxes and
        subscriptions, then applies payment projections. A failed delivery
        stops the cycle so the retry state stays visible; an unreachable
        service is reported as degraded instead of raising.
        """
        relayed = processed = failed = dead_lettered = rounds = 0
        degraded: set[str] = set()
        for _ in range(max_rounds):
            rounds += 1
            round_work = 0
            round_failed = 0
            try:
                moved = self.worker.relay_outbox()
            except BusUnavailableError:
                degraded.add("event-bus")
                break
            relayed += moved
            round_work += moved
            for name, client in (("ledger", self.ledger), ("reconciliation", self.reconciliation)):
                if name in degraded:
                    continue
                try:
                    drained = client.post("/internal/v1/worker/drain")
                except ServiceUnavailableError:
                    degraded.add(name)
                    continue
                relayed += int(drained["relayed"])
                processed += int(drained["processed"])
                failed += int(drained["failed"])
                dead_lettered += int(drained["dead_lettered"])
                round_work += int(drained["relayed"]) + int(drained["processed"])
                round_failed += int(drained["failed"])
            try:
                projection = self.worker.consume_once()
            except BusUnavailableError:
                degraded.add("event-bus")
                break
            processed += projection.processed
            failed += projection.failed
            dead_lettered += projection.dead_lettered
            round_work += projection.processed
            round_failed += projection.failed
            if round_failed:
                break
            if round_work == 0:
                break
        return PlatformCycleResult(
            relayed=relayed,
            processed=processed,
            failed=failed,
            dead_lettered=dead_lettered,
            rounds=rounds,
            degraded=tuple(sorted(degraded)),
        )
