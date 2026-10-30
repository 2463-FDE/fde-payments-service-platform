from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require_free_port(port: int) -> None:
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError as exc:
            message = f"Port {port} is already in use. Choose a task-owned free port."
            raise SystemExit(message) from exc


def main() -> int:
    api_port = int(os.getenv("API_PORT", "8461"))
    web_port = int(os.getenv("WEB_PORT", "8462"))
    require_free_port(api_port)
    require_free_port(web_port)

    environment = os.environ.copy()
    environment.setdefault("PAYMENTS_DATA_DIR", str(ROOT / ".local"))
    environment["API_PORT"] = str(api_port)
    environment["WEB_PORT"] = str(web_port)

    commands = [
        [
            str(ROOT / ".venv" / "bin" / "uvicorn"),
            "payments_platform.api:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
        ],
        ["npm", "--prefix", "apps/web", "run", "dev"],
    ]
    processes = [subprocess.Popen(command, cwd=ROOT, env=environment) for command in commands]

    def stop(_signum: int | None = None, _frame: object | None = None) -> None:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        raise SystemExit(0)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    print(f"API: http://127.0.0.1:{api_port}/api/health")
    print(f"Web: http://127.0.0.1:{web_port}")
    print("Both listeners were started by this script. Press Ctrl+C to stop only these processes.")

    try:
        return max(process.wait() for process in processes)
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()


if __name__ == "__main__":
    sys.exit(main())
