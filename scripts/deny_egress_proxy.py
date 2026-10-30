from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class DenyHandler(BaseHTTPRequestHandler):
    server_version = "MorrowfieldDenyProxy/1.0"

    def _deny(self) -> None:
        entry = {
            "at": datetime.now(UTC).isoformat(),
            "method": self.command,
            "target": self.path,
            "client": self.client_address[0],
            "action": "denied-without-upstream-connection",
        }
        log_path = Path(self.server.log_path)  # type: ignore[attr-defined]
        with log_path.open("a") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        self.send_response(403, "External egress denied")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(b"External egress denied by task-owned local proxy.\n")

    do_CONNECT = _deny
    do_DELETE = _deny
    do_GET = _deny
    do_HEAD = _deny
    do_OPTIONS = _deny
    do_PATCH = _deny
    do_POST = _deny
    do_PUT = _deny

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deny browser proxy requests without opening upstream sockets."
    )
    parser.add_argument("--port", type=int, default=8469)
    parser.add_argument("--log", type=Path, default=Path(".tmp/browser-egress-denied.jsonl"))
    args = parser.parse_args()
    args.log.parent.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), DenyHandler)
    server.log_path = str(args.log.resolve())  # type: ignore[attr-defined]
    print(f"deny-proxy=http://127.0.0.1:{args.port}", flush=True)
    print(f"log={args.log.resolve()}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
