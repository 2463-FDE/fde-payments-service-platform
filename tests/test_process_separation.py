"""Real process separation: four uvicorn processes, loopback HTTP only.

This is the executable proof that the boundaries are not folders: a payment
settles across processes, a SIGKILLed ledger leaves payments accepted but not
posted, and a restarted ledger catches up from the durable bus fixture.
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
OPERATOR = {"X-Demo-Role": "operator"}

FACTORIES = {
    "event-bus": ("payments_platform.bus.app:create_bus_app", "/bus/v1/health"),
    "ledger": ("payments_platform.ledger.app:create_ledger_app", "/internal/v1/health"),
    "reconciliation": (
        "payments_platform.reconciliation.app:create_reconciliation_app",
        "/internal/v1/health",
    ),
    "gateway": ("payments_platform.api:create_app", "/api/health"),
}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class LocalPlatform:
    def __init__(self, data_dir: Path) -> None:
        self.ports = {name: free_port() for name in FACTORIES}
        self.env = {
            **os.environ,
            "PAYMENTS_DATA_DIR": str(data_dir),
            "PAYMENTS_TRACE_LOG": "0",
            "PAYMENTS_WORKER": "1",
            "PAYMENTS_WORKER_INTERVAL": "0.1",
            "PAYMENTS_BUS_URL": f"http://127.0.0.1:{self.ports['event-bus']}",
            "PAYMENTS_LEDGER_URL": f"http://127.0.0.1:{self.ports['ledger']}",
            "PAYMENTS_RECONCILIATION_URL": f"http://127.0.0.1:{self.ports['reconciliation']}",
        }
        self.processes: dict[str, subprocess.Popen] = {}

    def start(self, name: str) -> None:
        factory, _ = FACTORIES[name]
        self.processes[name] = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                factory,
                "--factory",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.ports[name]),
                "--log-level",
                "warning",
            ],
            cwd=ROOT,
            env=self.env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.wait_healthy(name)

    def wait_healthy(self, name: str, timeout_seconds: float = 20.0) -> None:
        _, health_path = FACTORIES[name]
        url = f"http://127.0.0.1:{self.ports[name]}{health_path}"
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            try:
                if httpx.get(url, timeout=1).status_code == 200:
                    return
            except httpx.TransportError:
                time.sleep(0.1)
        raise AssertionError(f"{name} did not become healthy at {url}")

    def kill(self, name: str) -> None:
        process = self.processes.pop(name)
        process.send_signal(signal.SIGKILL)
        process.wait(timeout=10)

    def stop_all(self) -> None:
        for process in self.processes.values():
            if process.poll() is None:
                process.terminate()
        for process in self.processes.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

    def gateway(self) -> httpx.Client:
        return httpx.Client(
            base_url=f"http://127.0.0.1:{self.ports['gateway']}", timeout=5
        )


@pytest.fixture
def local_platform(tmp_path: Path) -> Iterator[LocalPlatform]:
    platform = LocalPlatform(tmp_path / "fixture")
    try:
        for name in FACTORIES:
            platform.start(name)
        yield platform
    finally:
        platform.stop_all()


def wait_for_state(client: httpx.Client, payment_id: str, state: str, timeout: float = 15.0):
    deadline = time.monotonic() + timeout
    detail: dict = {}
    while time.monotonic() < deadline:
        detail = client.get(f"/api/payments/{payment_id}", headers=OPERATOR).json()
        if detail["payment"]["state"] == state:
            return detail
        time.sleep(0.2)
    raise AssertionError(
        f"payment {payment_id} stayed {detail.get('payment', {}).get('state')}, wanted {state}"
    )


def create_payment(client: httpx.Client, key: str) -> str:
    response = client.post(
        "/api/payments",
        headers={**OPERATOR, "Idempotency-Key": key},
        json={
            "from_account_id": "acct-morrowfield-ops-2048",
            "beneficiary_name": "Harbor Tool Supply",
            "beneficiary_account_masked": "****6104",
            "amount": "42.50",
            "memo": "process separation proof",
            "simulation": "standard",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["paymentId"]


def test_settlement_crosses_processes_and_survives_a_killed_ledger(
    local_platform: LocalPlatform,
) -> None:
    with local_platform.gateway() as client:
        # Normal operation settles across four separate processes.
        first = create_payment(client, "proc-sep-key-00001")
        detail = wait_for_state(client, first, "settled")
        assert detail["journal"]["balanced"] is True
        assert detail["dependencies"] == {
            "event-bus": "up",
            "ledger": "up",
            "reconciliation": "up",
        }

        # The real legacy client binary works against the live gateway.
        terminal = subprocess.run(
            [
                sys.executable,
                str(ROOT / "clients" / "branch_terminal.py"),
                "--base",
                f"http://127.0.0.1:{local_platform.ports['gateway']}",
                "list",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert terminal.returncode == 0, terminal.stderr
        assert "pay_teller_000214" in terminal.stdout
        assert first in terminal.stdout

        # SIGKILL the ledger: payments stay accepted, the failure is visible.
        local_platform.kill("ledger")
        second = create_payment(client, "proc-sep-key-00002")
        time.sleep(1.0)
        degraded = client.get(f"/api/payments/{second}", headers=OPERATOR).json()
        assert degraded["payment"]["state"] == "accepted"
        assert degraded["journal"] is None
        assert degraded["dependencies"]["ledger"] == "down"
        health = client.get("/api/platform/health", headers=OPERATOR).json()
        assert health["services"]["ledger"]["status"] == "down"

        # Restarting the ledger catches up from the durable bus deliveries.
        local_platform.start("ledger")
        recovered = wait_for_state(client, second, "settled")
        assert recovered["journal"]["balanced"] is True
        entries = client.get("/api/ledger/entries", headers=OPERATOR).json()
        assert len(entries) == 2
