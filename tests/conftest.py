from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from payments_platform.api import create_app
from payments_platform.bus.app import create_bus_app
from payments_platform.config import Settings
from payments_platform.ledger.app import create_ledger_app
from payments_platform.reconciliation.app import create_reconciliation_app

# A dead loopback port: connections fail immediately, which is how tests
# rehearse a stopped sibling service.
DEAD_SERVICE = "http://127.0.0.1:9"


@dataclass
class Platform:
    """The four service apps composed in one process for deterministic tests.

    Worker threads stay off; tests drive delivery through the gateway's
    orchestrated cycle or each service's drain endpoint, exactly as the HTTP
    contracts expose them.
    """

    settings: Settings
    bus_app: FastAPI
    ledger_app: FastAPI
    reconciliation_app: FastAPI
    gateway_app: FastAPI
    gateway: TestClient
    internal_headers: dict[str, str]

    def bus_client(self) -> TestClient:
        return TestClient(self.bus_app)

    def ledger_client(self) -> TestClient:
        return TestClient(self.ledger_app)

    def reconciliation_client(self) -> TestClient:
        return TestClient(self.reconciliation_app)


def build_platform(
    data_dir: Path,
    *,
    ledger_up: bool = True,
    reconciliation_up: bool = True,
) -> Platform:
    settings = Settings(
        data_dir=data_dir,
        auto_process=True,
        trace_log=False,
        worker_enabled=False,
    )
    bus_app = create_bus_app(settings)
    ledger_app = create_ledger_app(settings, bus_http=TestClient(bus_app))
    reconciliation_app = create_reconciliation_app(settings, bus_http=TestClient(bus_app))
    gateway_app = create_app(
        settings,
        bus_http=TestClient(bus_app),
        ledger_http=(
            TestClient(ledger_app)
            if ledger_up
            else httpx.Client(base_url=DEAD_SERVICE, timeout=0.2)
        ),
        reconciliation_http=(
            TestClient(reconciliation_app)
            if reconciliation_up
            else httpx.Client(base_url=DEAD_SERVICE, timeout=0.2)
        ),
    )
    return Platform(
        settings=settings,
        bus_app=bus_app,
        ledger_app=ledger_app,
        reconciliation_app=reconciliation_app,
        gateway_app=gateway_app,
        gateway=TestClient(gateway_app),
        internal_headers={"X-Internal-Token": settings.internal_token},
    )


@pytest.fixture
def platform(tmp_path: Path) -> Platform:
    return build_platform(tmp_path / "fixture")


@pytest.fixture
def client(platform: Platform) -> Iterator[TestClient]:
    with platform.gateway as test_client:
        yield test_client


@pytest.fixture
def operator_headers() -> dict[str, str]:
    return {"X-Demo-Role": "operator"}


@pytest.fixture
def payment_payload() -> dict[str, object]:
    return {
        "from_account_id": "acct-morrowfield-ops-2048",
        "beneficiary_name": "Harbor Tool Supply",
        "beneficiary_account_masked": "****6104",
        "amount": "184.25",
        "memo": "Fixture order 4816",
        "simulation": "standard",
    }
