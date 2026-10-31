# Service catalog

The platform runs as four task-owned loopback processes. Each service owns its SQLite store and transactional outbox and reaches its siblings only over versioned local HTTP contracts. `scripts/launch_platform.py` (used by `make run`) starts them in dependency order and restarts one with `--only <service>`.

| Service | Port | Owner responsibility | Store | Contract |
| --- | --- | --- | --- | --- |
| Payment gateway | 8461 | Public v1 API and web workbench, synthetic accounts, balance reservation, idempotency key and request hash, payment state projection, teller-import history, dependency aggregation | `payments.sqlite3` | Public `/api/*` v1 (frozen keys in [`contracts/public/v1`](../contracts/public/v1/payment.frozen.json)) |
| Ledger | 8463 | Exactly one journal per payment, two balanced lines, duplicate-event handling | `ledger.sqlite3` | `ledger-internal-v1` (`/internal/v1/*`) |
| Reconciliation | 8464 | Synthetic clearing record, amount comparison, exception and analyst resolution | `reconciliation.sqlite3` | `reconciliation-internal-v1` (`/internal/v1/*`) |
| Event bus fixture | 8465 | Event identity and fan-out, per-consumer deliveries, leases, redelivery, dead letters, replay audit | `events.sqlite3` | `bus-v1` (`/bus/v1/*`) |
| Web workbench | 8462 (dev) | Payment form, proof lane, service board, exception queue, change briefs, local role state | Browser memory and URL | Same-origin public v1 |

## Consumers and topics

Subscriptions are declared in [`bus/app.py`](../src/payments_platform/bus/app.py):

| Consumer | Topics | Handler owner |
| --- | --- | --- |
| `ledger` | `payment.created.v1` | Ledger service |
| `reconciliation` | `ledger.posted.v1` | Reconciliation service |
| `payment-projection` | `ledger.posted.v1`, `reconciliation.matched.v1`, `reconciliation.exception.v1` | Payment gateway |

Each service process runs its own worker loop ([`shared/worker.py`](../src/payments_platform/shared/worker.py)): relay the local outbox to the bus, poll the service's subscription, handle, then ack or nack. The gateway's `/api/operations/cycle` drives one deterministic settlement cycle across all processes for tests and demos.

## Shared contracts

- Event keys use the payment identifier so one causal path can be inspected.
- Event IDs emitted by service outboxes are deterministic per business outcome; the bus rejects duplicate event identity.
- Delivery is at-least-once: an expired lease or a replay redelivers, so consumers still enforce business idempotency. Event identity alone is not enough.
- All money is integer cents and one currency per payment.
- Service actions never trust the browser role state without checking the request header server-side.
- Internal APIs require the shared `X-Internal-Token` fixture token; health endpoints stay open for the launcher.
- The public v1 keys read by [`clients/branch_terminal.py`](../clients/branch_terminal.py) are frozen; additions are allowed, removals and renames are not. `tests/test_contract_compatibility.py` enforces this against live responses.

## Deliberate teaching debt

- The event transport is a SQLite-backed, HTTP-polled fixture, not Kafka: no partitions, consumer-group rebalancing, broker replication or schema registry.
- Local roles are headers, and every internal caller shares one static token instead of a real service identity (Week 9 target).
- Structured logs and `X-Trace-Id` propagation are not OpenTelemetry instrumentation (Week 8 target).
- Clearing is generated deterministically from the payment instead of arriving from a bank rail (Week 10 target).
- The teller-import history ([failure model](failure-model.md#teller-import-history)) is frozen 1996 data with pre-cutover shapes that every surface must keep rendering.

Each item has an explicit later change request and is not evidence of the future integration.
