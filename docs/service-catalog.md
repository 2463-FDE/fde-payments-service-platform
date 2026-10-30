# Service catalog

The baseline runs in one FastAPI process to keep first-days use small, but each boundary owns a separate SQLite store and outbox. Network separation is not required to practice ownership, event contracts, idempotency, or evidence.

| Boundary | Owner responsibility | Store | Input | Output |
| --- | --- | --- | --- | --- |
| Payment initiation | Synthetic accounts, balance reservation, idempotency key and request hash, payment state projection | `payments.sqlite3` | `POST /api/payments`, ledger and reconciliation events | `payment.created.v1` and API projections |
| Ledger | Exactly one journal per payment, two balanced lines, duplicate-event handling | `ledger.sqlite3` | `payment.created.v1` | `ledger.posted.v1` |
| Reconciliation | Synthetic clearing record, amount comparison, exception and analyst resolution | `reconciliation.sqlite3` | `ledger.posted.v1`, analyst action | matched or exception event |
| Event fixture | Outbox relay, event identity, attempts, retries, dead letters, replay audit | `events.sqlite3` | service outboxes | handler delivery records |
| Web workbench | Payment form, proof lane, exception queue, change briefs, local role state | Browser memory and URL | Same-origin API | Operator-visible evidence |

## Shared contracts

- Event keys use the payment identifier so one causal path can be inspected.
- Event IDs emitted by service outboxes are deterministic per business outcome.
- Consumers still enforce business idempotency. Event identity alone is not enough.
- All money is integer cents and one currency per payment.
- Service actions never trust the browser role state without checking the request header server-side.

## Deliberate teaching debt

- The event transport is a SQLite fixture, not Kafka.
- Service boundaries are composed in one process.
- Local roles are headers, not signed identity.
- Structured logs and trace IDs are not OpenTelemetry instrumentation.
- Clearing is generated deterministically from the payment instead of arriving from a bank rail.

Each item has an explicit later change request and is not evidence of the future integration.
