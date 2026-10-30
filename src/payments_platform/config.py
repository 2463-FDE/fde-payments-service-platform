from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Task-owned local ports. The gateway keeps the original 8461 so existing
# clients and bookmarks continue to work; the web dev server stays on 8462.
DEFAULT_GATEWAY_PORT = 8461
DEFAULT_LEDGER_PORT = 8463
DEFAULT_RECONCILIATION_PORT = 8464
DEFAULT_BUS_PORT = 8465


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    auto_process: bool = True
    trace_log: bool = True
    max_event_attempts: int = 3
    # Background worker loops inside each service process. Tests compose the
    # services in one process and drive drains explicitly instead.
    worker_enabled: bool = True
    worker_interval_seconds: float = 0.5
    bus_lease_seconds: int = 30
    # Teaching debt: a single shared static token guards internal APIs.
    # Week 9 hardening replaces it with real service identity.
    internal_token: str = "local-fixture-internal"
    bus_url: str = f"http://127.0.0.1:{DEFAULT_BUS_PORT}"
    ledger_url: str = f"http://127.0.0.1:{DEFAULT_LEDGER_PORT}"
    reconciliation_url: str = f"http://127.0.0.1:{DEFAULT_RECONCILIATION_PORT}"

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            data_dir=Path(os.getenv("PAYMENTS_DATA_DIR", ".local")).resolve(),
            auto_process=os.getenv("PAYMENTS_AUTO_PROCESS", "1") == "1",
            trace_log=os.getenv("PAYMENTS_TRACE_LOG", "1") == "1",
            worker_enabled=os.getenv("PAYMENTS_WORKER", "1") == "1",
            worker_interval_seconds=float(os.getenv("PAYMENTS_WORKER_INTERVAL", "0.5")),
            bus_lease_seconds=int(os.getenv("PAYMENTS_BUS_LEASE_SECONDS", "30")),
            internal_token=os.getenv("PAYMENTS_INTERNAL_TOKEN", "local-fixture-internal"),
            bus_url=os.getenv("PAYMENTS_BUS_URL", f"http://127.0.0.1:{DEFAULT_BUS_PORT}"),
            ledger_url=os.getenv("PAYMENTS_LEDGER_URL", f"http://127.0.0.1:{DEFAULT_LEDGER_PORT}"),
            reconciliation_url=os.getenv(
                "PAYMENTS_RECONCILIATION_URL",
                f"http://127.0.0.1:{DEFAULT_RECONCILIATION_PORT}",
            ),
        )

    @property
    def payment_db(self) -> Path:
        return self.data_dir / "payments.sqlite3"

    @property
    def ledger_db(self) -> Path:
        return self.data_dir / "ledger.sqlite3"

    @property
    def reconciliation_db(self) -> Path:
        return self.data_dir / "reconciliation.sqlite3"

    @property
    def event_db(self) -> Path:
        return self.data_dir / "events.sqlite3"
