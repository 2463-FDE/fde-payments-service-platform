"""Branch terminal: the legacy client the platform must not break.

Fictional branch operations staff still run this stdlib-only script against
the public v1 API. It reads the exact keys frozen in
``contracts/public/v1`` and exits non-zero when any of them is missing or
renamed, so it doubles as an executable compatibility check.

Teams extending the platform may add fields, never remove or rename the keys
this terminal reads. The script itself is maintained by the (fictional)
branch tooling team and is not part of the modernization backlog.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

# The frozen v1 keys this terminal depends on. Removing or renaming any of
# these in the public API breaks every branch.
PAYMENT_KEYS = (
    "paymentId",
    "fromAccountId",
    "beneficiaryName",
    "beneficiaryAccountMasked",
    "amount",
    "memoDisplay",
    "state",
    "createdAt",
    "idempotentReplay",
)
DETAIL_KEYS = ("payment", "events", "journal", "reconciliation")


class ContractViolation(RuntimeError):
    pass


def _require_keys(payload: dict, keys: tuple[str, ...], context: str) -> None:
    missing = [key for key in keys if key not in payload]
    if missing:
        raise ContractViolation(f"{context} is missing frozen v1 keys: {', '.join(missing)}")


def _request(base: str, path: str, role: str, *, method: str = "GET", headers=None, body=None):
    request = urllib.request.Request(
        f"{base}{path}", method=method, data=body, headers={"X-Demo-Role": role, **(headers or {})}
    )
    if body is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310 loopback demo
            return json.loads(response.read()), response.status
    except urllib.error.HTTPError as error:
        return json.loads(error.read() or b"{}"), error.code


def cmd_health(base: str, role: str) -> int:
    payload, _ = _request(base, "/api/health", role)
    _require_keys(payload, ("application", "version", "mode"), "health")
    print(f"{payload['application']} {payload['version']} [{payload['mode']}]")
    return 0


def cmd_list(base: str, role: str) -> int:
    payload, status = _request(base, "/api/bootstrap", role)
    if status != 200:
        print(f"bootstrap failed: {payload.get('detail', status)}", file=sys.stderr)
        return 1
    _require_keys(payload, ("accounts", "payments"), "bootstrap")
    for payment in payload["payments"]:
        _require_keys(payment, PAYMENT_KEYS, "payment row")
        print(
            f"{payment['paymentId']:<24} {payment['state']:<13} "
            f"{payment['amount']['display']:>12}  {payment['beneficiaryName']}"
        )
    return 0


def cmd_show(base: str, role: str, payment_id: str) -> int:
    payload, status = _request(base, f"/api/payments/{payment_id}", role)
    if status == 404:
        print("payment not found", file=sys.stderr)
        return 1
    _require_keys(payload, DETAIL_KEYS, "payment detail")
    payment = payload["payment"]
    _require_keys(payment, PAYMENT_KEYS, "payment")
    print(f"payment  {payment['paymentId']} {payment['state']}")
    print(f"amount   {payment['amount']['display']} to {payment['beneficiaryName']}")
    journal = payload["journal"]
    print(f"journal  {journal['journalId'] if journal else '(none visible)'}")
    item = payload["reconciliation"]
    print(f"recon    {item['state'] if item else '(none visible)'}")
    return 0


def cmd_pay(base: str, role: str, args: argparse.Namespace) -> int:
    body = json.dumps(
        {
            "from_account_id": args.from_account,
            "beneficiary_name": args.to_name,
            "beneficiary_account_masked": args.masked,
            "amount": args.amount,
            "memo": args.memo,
            "simulation": "standard",
        }
    ).encode()
    payload, status = _request(
        base,
        "/api/payments",
        role,
        method="POST",
        headers={"Idempotency-Key": args.key},
        body=body,
    )
    if status not in (200, 201):
        print(f"payment rejected ({status}): {payload.get('detail')}", file=sys.stderr)
        return 1
    _require_keys(payload, PAYMENT_KEYS, "created payment")
    replay = " (idempotent replay)" if payload["idempotentReplay"] else ""
    print(f"accepted {payload['paymentId']}{replay}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Legacy Morrowfield branch terminal (v1 only).")
    parser.add_argument("--base", default="http://127.0.0.1:8461")
    parser.add_argument("--role", default="operator")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("health")
    commands.add_parser("list")
    show = commands.add_parser("show")
    show.add_argument("payment_id")
    pay = commands.add_parser("pay")
    pay.add_argument("--key", required=True)
    pay.add_argument("--from-account", required=True)
    pay.add_argument("--to-name", required=True)
    pay.add_argument("--masked", required=True)
    pay.add_argument("--amount", required=True)
    pay.add_argument("--memo", default="")
    args = parser.parse_args(argv)

    try:
        if args.command == "health":
            return cmd_health(args.base, args.role)
        if args.command == "list":
            return cmd_list(args.base, args.role)
        if args.command == "show":
            return cmd_show(args.base, args.role, args.payment_id)
        if args.command == "pay":
            return cmd_pay(args.base, args.role, args)
    except ContractViolation as violation:
        print(f"V1 CONTRACT BROKEN: {violation}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"gateway unreachable: {error}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
