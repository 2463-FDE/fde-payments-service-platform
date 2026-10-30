from __future__ import annotations

from dataclasses import asdict

from payments_platform.config import Settings
from payments_platform.runtime import PlatformRuntime


def main() -> None:
    runtime = PlatformRuntime.create(Settings.from_env())
    print("Payments")
    for payment in runtime.payment_repository.list():
        print(asdict(payment))
    print("\nEvents")
    for event in reversed(runtime.events.list()):
        print(asdict(event))
    print("\nJournal entries")
    for entry in runtime.ledger_repository.list():
        print(asdict(entry))
    print("\nReconciliation")
    for item in runtime.reconciliation_repository.list():
        print(asdict(item))


if __name__ == "__main__":
    main()
