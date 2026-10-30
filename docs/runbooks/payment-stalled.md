# Runbook: payment stalled before reconciliation

## Symptom

The payment remains `accepted` or `ledger-posted`, or the proof lane shows an event in `retry` or `dead_letter`.

## Start from operator evidence

1. Open **Proof lane** and note the payment ID, current state, event topic, attempt count and last error.
2. Confirm the API identity at `/api/health` says `Morrowfield Payment Control` and `synthetic-local-only`.
3. Inspect the same local state without a browser:

   ```bash
   PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
   ```

4. If `payment.created.v1` is in `retry` after the controlled one-time timeout, use **Retry eligible event** or:

   ```bash
   curl -sS -X POST \
     -H 'X-Demo-Role: operator' \
     http://127.0.0.1:8461/api/operations/cycle
   ```

5. Confirm one journal exists, its debit equals its credit, and reconciliation then appears.

## Do not replay blindly

Replay is safe only after checking consumer idempotency. The local ledger enforces one journal per payment, but a future Kafka or external adapter must prove its own duplicate behavior.

## Dead letter

If the event reached `dead_letter`, capture the event, error and attempt history. Do not edit SQLite directly. Decide whether the fault is transient, the payload is invalid, or the handler contract changed. Repair first, then use the explicit replay action and verify that no duplicate journal was created.

## Escalation evidence

Provide payment ID, event IDs, attempts, trace ID, journal ID or absence, reconciliation ID or absence, the exact local command, and the current commit. Never attach `.local` database files to a real support channel.
