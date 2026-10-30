# Failure and idempotency model

## Payment request

`POST /api/payments` requires an `Idempotency-Key`.

- New key and valid request: reserve the source balance once, write the payment and `payment.created.v1` outbox row in one SQLite transaction, then return 201.
- Same key and same normalized request: return the original payment with 200 and `idempotentReplay: true`. Do not reserve funds or write another source event.
- Same key and changed request: return 409. The existing payment is unchanged.
- Blocked account or insufficient funds: return 422 before any payment or outbox row is written.

## Outbox and event delivery

Every bounded service writes its state and outbox row in the same service-owned transaction. The local relay copies undispatched rows into the event fixture and marks them dispatched. The event store rejects duplicate event IDs.

This reduces the write-then-publish gap locally. It does not prove distributed exactly-once delivery.

## Consumer behavior

- Ledger uses a unique payment ID and source event ID. Replaying a payment event cannot create a second journal.
- The journal must have equal debit and credit totals before the handler succeeds.
- Reconciliation uses a unique payment ID and journal ID. A repeated ledger event returns the existing comparison.
- Payment projections ignore a repeated transition to the same state.

## Controlled failures

### Ledger timeout once

The first delivery of `payment.created.v1` raises a synthetic timeout. The event records status `retry`, attempt `1`, and the error. The platform cycle stops so the operator can observe the failure. A later cycle retries the same event, posts one journal, and completes reconciliation.

### Clearing amount mismatch

Reconciliation creates a clearing amount exactly 137 cents above the journal. The difference is fixture data, not a production metric. It emits `reconciliation.exception.v1` and moves the payment to `exception`. Only the reconciliation analyst role can resolve the item.

### Dead letter

The fixture moves an event to `dead_letter` after three failed attempts. There is intentionally no automatic recovery from a dead letter. Teams must inspect the event and decide whether replay is safe.

## Replay

Replay requires the operator role and `X-Confirm-Replay: replay-local-event`. It clones the source event with a new event ID and records `replayOf`. Business idempotency still prevents a duplicate journal.

## What this does not prove

- Kafka producer transactions, partition ordering, consumer-group rebalancing or lag.
- Cross-process atomicity.
- Network retry, broker outage or schema registry behavior.
- Production account reservation or settlement semantics.
