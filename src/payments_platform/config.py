from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    auto_process: bool = True
    trace_log: bool = True
    max_event_attempts: int = 3

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            data_dir=Path(os.getenv("PAYMENTS_DATA_DIR", ".local")).resolve(),
            auto_process=os.getenv("PAYMENTS_AUTO_PROCESS", "1") == "1",
            trace_log=os.getenv("PAYMENTS_TRACE_LOG", "1") == "1",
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
