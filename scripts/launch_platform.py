from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UVICORN = ROOT / ".venv" / "bin" / "uvicorn"

SERVICES: dict[str, dict[str, object]] = {
    "event-bus": {
        "factory": "payments_platform.bus.app:create_bus_app",
        "port_env": "BUS_PORT",
        "default_port": 8465,
        "health_path": "/bus/v1/health",
    },
    "ledger": {
        "factory": "payments_platform.ledger.app:create_ledger_app",
        "port_env": "LEDGER_PORT",
        "default_port": 8463,
        "health_path": "/internal/v1/health",
    },
    "reconciliation": {
        "factory": "payments_platform.reconciliation.app:create_reconciliation_app",
        "port_env": "RECONCILIATION_PORT",
        "default_port": 8464,
        "health_path": "/internal/v1/health",
    },
    "gateway": {
        "factory": "payments_platform.api:create_app",
        "port_env": "API_PORT",
        "default_port": 8461,
        "health_path": "/api/health",
    },
}


def require_free_port(port: int) -> None:
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError as exc:
            message = f"Port {port} is already in use. Choose a task-owned free port."
            raise SystemExit(message) from exc


def wait_for_health(port: int, path: str, timeout_seconds: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    url = f"http://127.0.0.1:{port}{path}"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:  # noqa: S310 loopback only
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(0.2)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Start the local Morrowfield platform: event-bus fixture, ledger, "
            "reconciliation, then the payment gateway. Loopback-only, synthetic data."
        )
    )
    parser.add_argument(
        "--without",
        action="append",
        default=[],
        choices=sorted(SERVICES),
        help="Skip a service to rehearse a degraded dependency.",
    )
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        choices=sorted(SERVICES),
        help="Start only the named service(s), e.g. to restart one beside a running platform.",
    )
    parser.add_argument(
        "--print-ports", action="store_true", help="Print the resolved ports and exit."
    )
    args = parser.parse_args()
    if args.only and args.without:
        parser.error("--only and --without cannot be combined")

    ports = {
        name: int(os.getenv(str(spec["port_env"]), str(spec["default_port"])))
        for name, spec in SERVICES.items()
    }
    if args.print_ports:
        print(json.dumps(ports))
        return 0

    if args.only:
        selected = [name for name in SERVICES if name in args.only]
    else:
        selected = [name for name in SERVICES if name not in args.without]
    for name in selected:
        require_free_port(ports[name])

    environment = os.environ.copy()
    environment.setdefault("PAYMENTS_DATA_DIR", str(ROOT / ".local"))
    environment.setdefault("PAYMENTS_BUS_URL", f"http://127.0.0.1:{ports['event-bus']}")
    environment.setdefault("PAYMENTS_LEDGER_URL", f"http://127.0.0.1:{ports['ledger']}")
    environment.setdefault(
        "PAYMENTS_RECONCILIATION_URL", f"http://127.0.0.1:{ports['reconciliation']}"
    )

    processes: dict[str, subprocess.Popen] = {}

    def stop(_signum: int | None = None, _frame: object | None = None) -> None:
        for process in processes.values():
            if process.poll() is None:
                process.terminate()
        for process in processes.values():
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        raise SystemExit(0)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    for name in selected:
        spec = SERVICES[name]
        command = [
            str(UVICORN),
            str(spec["factory"]),
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(ports[name]),
        ]
        processes[name] = subprocess.Popen(command, cwd=ROOT, env=environment)
        if wait_for_health(ports[name], str(spec["health_path"])):
            print(f"{name}: up on http://127.0.0.1:{ports[name]}{spec['health_path']}")
        else:
            print(f"{name}: did not report healthy; check its output above")

    skipped = sorted(args.without)
    if skipped:
        print(f"Skipped on purpose (degraded rehearsal): {', '.join(skipped)}")
    print(f"Workbench: http://127.0.0.1:{ports['gateway']}")
    print("All listeners are task-owned loopback processes. Ctrl+C stops only them.")

    try:
        while any(process.poll() is None for process in processes.values()):
            for name, process in list(processes.items()):
                code = process.poll()
                if code is not None:
                    # A crashed service is an observable partial failure, not a
                    # platform teardown. Restart it with --only <name>.
                    print(
                        f"{name} exited with {code}; the rest keep running. "
                        f"Restart it with: python scripts/launch_platform.py --only {name}"
                    )
                    del processes[name]
            time.sleep(0.5)
    finally:
        for process in processes.values():
            if process.poll() is None:
                process.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
