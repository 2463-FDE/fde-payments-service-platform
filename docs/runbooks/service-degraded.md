# Runbook: a sibling service is degraded

## Symptom

The service board shows a red process, `/api/platform/health` lists it under `degraded`, payment detail shows "service unreachable" where evidence should be, or `/api/operations/cycle` returns a non-empty `degraded` list while payments sit in `accepted`.

## Separate trigger, masking condition and symptom

- **Trigger:** the process exited, was killed, or never started (`--without` rehearses this).
- **Masking condition:** payment acceptance keeps succeeding — the gateway commits the payment and its outbox row locally, so nothing fails at the form.
- **Symptom:** states stop advancing and the bus backlog for the dead consumer grows.

Diagnosing means naming all three, not just the symptom.

## Diagnose from operator evidence

1. Open the service board or:

   ```bash
   curl -sS -H 'X-Demo-Role: operator' http://127.0.0.1:8461/api/platform/health
   ```

2. Confirm which process is down and check the bus backlog in the same response (`bus.deliveries.available` and per-consumer counts).
3. Inspect state without a browser:

   ```bash
   PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
   ```

4. Do not reset data and do not stop listeners you did not start. The backlog is durable work, not corruption.

## Recover

Restart only the dead process:

```bash
.venv/bin/python scripts/launch_platform.py --only ledger
```

Then advance one cycle (service board refresh, or `POST /api/operations/cycle` as operator) and verify the stuck payments settle. Nothing needs replaying: pending deliveries were waiting, not lost.

## If the backlog does not drain

- A delivery stuck in `leased` means a worker died mid-attempt; its lease expires on its own, or rehearse expiry with `POST /bus/v1/leases/expire` (internal token required).
- A delivery in `dead_letter` exhausted its attempts; follow [the stalled-payment runbook](payment-stalled.md) before any replay.

## Escalation evidence

Provide the down service name, its exit output, `platform/health` JSON, bus stats, one affected payment ID with its detail JSON, the exact restart command used, and the current commit.
