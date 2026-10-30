from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

from payments_platform.bus.app import SUBSCRIPTIONS
from payments_platform.bus.store import BusStore
from payments_platform.config import Settings
from payments_platform.ledger.repository import LedgerRepository
from payments_platform.payments.repository import PaymentRepository
from payments_platform.reconciliation.repository import ReconciliationRepository


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reset only this repository's local synthetic data."
    )
    parser.add_argument("--remove-only", action="store_true")
    args = parser.parse_args()

    settings = Settings.from_env()
    project_root = Path(__file__).resolve().parents[1]
    allowed_root = (project_root / ".local").resolve()
    target = settings.data_dir.resolve()
    if target != allowed_root and os.getenv("ALLOW_TEMP_DATA_RESET") != "1":
        raise SystemExit(f"Refusing to remove non-default data directory: {target}")
    if target.exists():
        shutil.rmtree(target)
    if not args.remove_only:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        PaymentRepository(settings.payment_db).initialize()
        LedgerRepository(settings.ledger_db).initialize()
        ReconciliationRepository(settings.reconciliation_db).initialize()
        BusStore(settings.event_db).initialize(SUBSCRIPTIONS)
        print(f"Reset synthetic fixture at {target}")


if __name__ == "__main__":
    main()
