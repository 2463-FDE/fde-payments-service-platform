# Failure and idempotency model

## Payment request

`POST /api/payments` requires an `Idempotency-Key`.

- New key and valid request: reserve the source balance once, write the payment and `payment.created.v1` outbox row in one SQLite transaction, then return 201.
- Same key and same normalized request: return the original payment with 200 and `idempotentReplay: true`. Do not reserve funds or write another source event.
- Same key and changed request: return 409. The existing payment is unchanged.
- Blocked account or insufficient funds: return 422 before any payment or outbox row is written.
- The event-bus fixture being down does not block acceptance: the outbox row waits, and a later relay delivers it (`tests/test_service_boundaries.py`).

## Outbox and bus delivery

Every service writes its state and outbox row in the same service-owned transaction, then its worker relays undispatched rows to the event-bus fixture over HTTP. The bus rejects duplicate event identity and fans each accepted event out to one delivery per subscribed consumer.

Delivery is at-least-once with leases:

- a poll leases the next available delivery and increments its attempt count;
- an acked lease marks the delivery processed;
- a nack or an expired lease returns it to available for redelivery;
- after three failed attempts the delivery is dead-lettered for that consumer;
- a lease that expired cannot ack late: the bus answers 409 `lease lost`.

This narrows the write-then-publish gap locally and makes redelivery real across processes. It still does not prove Kafka producer transactions, partition ordering, consumer-group rebalancing or broker failure.

## Consumer behavior

- Ledger uses a unique payment ID and source event ID. A redelivered or replayed payment event cannot create a second journal.
- The journal must have equal debit and credit totals before the handler acks.
- Reconciliation uses a unique payment ID and journal ID. A repeated ledger event returns the existing comparison.
- Payment projections ignore a repeated transition to the same state.
- A projection aimed at a teller-import payment raises: the import is frozen history, and the failed delivery stays observable on the bus.

## Controlled failures

### Ledger timeout once

The first delivery of `payment.created.v1` raises a synthetic timeout. The delivery records attempt `1` and the error, the aggregate event state shows `retry`, and the cycle stops so the operator can observe it. A later cycle redelivers the same event, posts one journal, and completes reconciliation.

### Clearing amount mismatch

Reconciliation creates a clearing amount exactly 137 cents above the journal. The difference is fixture data, not a production metric. It emits `reconciliation.exception.v1` and moves the payment to `exception`. Only the reconciliation analyst role can resolve the item.

### Degraded sibling service

Stop one process (or start without it: `scripts/launch_platform.py --without ledger`). Payments are still accepted; deliveries accumulate on the bus; the service board and `/api/platform/health` name the down process; payment detail distinguishes "no journal yet" from "ledger unreachable". Restarting the process (`--only ledger`) catches up without replaying anything. Distinguish the three layers while diagnosing:

- **trigger** — the process is down or unreachable;
- **masking condition** — acceptance still succeeds, so nothing fails loudly at the API;
- **symptom** — payments sit in `accepted` and the bus backlog grows.

### Interrupted delivery

SIGKILL a worker between poll and ack. The lease expires, the delivery returns to available with a higher attempt count, and business idempotency keeps the result single. `tests/test_process_separation.py` exercises this with real processes; `POST /bus/v1/leases/expire` rehearses it deterministically.

### Dead letter

The fixture dead-letters a delivery after three failed attempts for that consumer. There is intentionally no automatic recovery. Teams must inspect the event, decide whether replay is safe, and prove no duplicate side effect.

## Teller-import history

Four payments imported from the retired 1996 Morrowfield Teller system live in the payment store with `schema_rev = 1`:

- pre-cutover masked formats (`A/4471`) that every surface must render verbatim;
- whole-dollar amounts and teller memo codes;
- journals archived to microfiche — they do not exist in the ledger service;
- one `exception` (`pay_teller_000455`) that no reconciliation record explains.

Executable obligations (`tests/test_legacy_teller_import.py`):

- state transitions on teller rows raise `LegacyRecordFrozenError`;
- teller rows never produce bus events;
- `GET /api/accounts/{id}/statement` always includes them, with pinned totals;
- re-running setup never duplicates or "fixes" them.

Deleting or normalizing this history is not modernization; carrying it safely through every change is.

## Replay

Replay requires the operator role and `X-Confirm-Replay: replay-local-event`. The bus clones the source event with a new event ID, records `replayOf` and who requested it, and fans out fresh deliveries. Business idempotency still prevents a duplicate journal.

## What this does not prove

- Kafka producer transactions, partition ordering, consumer-group rebalancing or lag.
- Cross-process atomicity: each service is atomic only with its own store.
- Broker outage or schema registry behavior.
- Production account reservation or settlement semantics.
