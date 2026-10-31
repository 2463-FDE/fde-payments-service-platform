# Runbook: payment stalled before reconciliation

## Symptom

The payment remains `accepted` or `ledger-posted`, or the proof lane shows an event in `retry` or `dead_letter`.

## Start from operator evidence

1. Check the service board first. A stalled payment with a red process is a degraded dependency, not an event failure: switch to [the degraded-service runbook](service-degraded.md).
2. Open **Proof lane** and note the payment ID, current state, event topic, attempt count and last error.
3. Confirm the API identity at `/api/health` says `Morrowfield Payment Control` and `synthetic-local-only`.
4. Inspect the same local state without a browser:

   ```bash
   PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
   ```

5. If `payment.created.v1` is in `retry` after the controlled one-time timeout, use **Retry eligible event** or:

   ```bash
   curl -sS -X POST \
     -H 'X-Demo-Role: operator' \
     http://127.0.0.1:8461/api/operations/cycle
   ```

6. Confirm one journal exists, its debit equals its credit, and reconciliation then appears.
7. A teller-import docket (legacy chip, `pay_teller_*`) is never stalled: it is frozen 1996 history with no events, no journal and, for `pay_teller_000455`, an exception that predates reconciliation. Do not try to advance it.

## Do not replay blindly

Replay is safe only after checking consumer idempotency. The local ledger enforces one journal per payment, but a future Kafka or external adapter must prove its own duplicate behavior.

## Dead letter

If the event reached `dead_letter`, capture the event, error and attempt history. Do not edit SQLite directly. Decide whether the fault is transient, the payload is invalid, or the handler contract changed. Repair first, then use the explicit replay action and verify that no duplicate journal was created.

## Escalation evidence

Provide payment ID, event IDs, attempts, trace ID, journal ID or absence, reconciliation ID or absence, the exact local command, and the current commit. Never attach `.local` database files to a real support channel.
