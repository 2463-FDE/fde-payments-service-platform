# First days in Morrowfield Payment Control

This guide is consumable without Understand Anything or Archify.

## 1. Prove the local identity

```bash
make setup
make run
```

`make run` starts four task-owned loopback processes — event bus (8465), ledger (8463), reconciliation (8464), then the payment gateway (8461) — and prints each health URL. Before opening the app, confirm the gateway belongs to this repository:

```bash
curl -sS http://127.0.0.1:8461/api/health
```

Expected identity fields:

- `application`: `Morrowfield Payment Control`
- `mode`: `synthetic-local-only`
- `eventTransport`: `sqlite-fixture-not-kafka`
- `topology`: the three sibling service URLs

Then open <http://127.0.0.1:8461>. The service board under the task tabs should show all four processes up.

## 2. Follow one payment

Use the default form values and choose **Clear normally**.

The request path crosses all four processes:

1. [`PaymentForm.tsx`](../apps/web/src/components/PaymentForm.tsx) sends `POST /api/payments` with a local role and idempotency key.
2. [`api.py`](../src/payments_platform/api.py) (gateway) validates role and input, then calls the payment service.
3. [`payments/service.py`](../src/payments_platform/payments/service.py) normalizes the request and hashes its business payload.
4. [`payments/repository.py`](../src/payments_platform/payments/repository.py) reserves funds and writes the payment plus outbox row in one transaction.
5. The gateway worker ([`shared/worker.py`](../src/payments_platform/shared/worker.py)) relays the outbox row to the event-bus fixture over HTTP ([`bus/app.py`](../src/payments_platform/bus/app.py)).
6. The ledger process polls its subscription, and [`ledger/service.py`](../src/payments_platform/ledger/service.py) writes one balanced journal, emitting `ledger.posted.v1`.
7. The reconciliation process consumes it, and [`reconciliation/service.py`](../src/payments_platform/reconciliation/service.py) creates and compares the synthetic clearing record.
8. The gateway's payment-projection consumer updates the operator-visible state.

Open **Proof lane** and match those steps to the visible event, journal and clearing evidence. The event rows aggregate per-consumer deliveries; `ledger.posted.v1` is consumed by both reconciliation and the payment projection.

## 3. Inspect state outside the UI

```bash
PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
```

The files under `.local` are disposable synthetic state, one per service:

- `payments.sqlite3` (gateway, including the frozen 1996 teller import)
- `ledger.sqlite3`
- `reconciliation.sqlite3`
- `events.sqlite3` (bus fixture)

Reset them with `make reset`. Never commit `.local`.

## 4. Reproduce the failure paths

### Retry

Initiate a payment with **Ledger times out once**. The first delivery fails, the event shows `retry` with attempt 1, and no journal exists. Advance the retry from Proof lane. Verify a journal appears once and the attempt count becomes two.

### Exception

Initiate a payment with **Clearing amount mismatch**. The payment becomes `exception`. Switch to **Reconciliation analyst**, open **Exceptions**, and resolve it with a synthetic note.

### Degraded service

Stop everything (Ctrl+C), then start without the ledger:

```bash
.venv/bin/python scripts/launch_platform.py --without ledger
```

Initiate a payment: it stays `accepted`, the service board turns red for the ledger, and the proof lane says the journal store is unreachable rather than empty. Restart the ledger in a second terminal:

```bash
.venv/bin/python scripts/launch_platform.py --only ledger
```

Watch the backlog drain and the payment settle. Read [the degraded-service runbook](runbooks/service-degraded.md) for the trigger / masking condition / symptom discipline.

### Legacy history

Open one of the `Teller 1996` dockets in the recent list. It has no events, a microfiche-archived journal, and — for `pay_teller_000455` — an exception that no reconciliation record explains. [ADR-0005](adr/ADR-0005-teller-import-compatibility.md) explains why it must stay that way.

Read [the failure model](failure-model.md) and [the stalled-payment runbook](runbooks/payment-stalled.md) before changing retry or replay behavior.

## 5. Locate tests

- [`test_payment_journey.py`](../tests/test_payment_journey.py): happy path, idempotency, retry and replay.
- [`test_service_boundaries.py`](../tests/test_service_boundaries.py): degraded siblings, outbox durability, interrupted delivery, internal auth.
- [`test_process_separation.py`](../tests/test_process_separation.py): real processes, SIGKILL and catch-up, the legacy terminal client.
- [`test_legacy_teller_import.py`](../tests/test_legacy_teller_import.py): frozen-history obligations.
- [`test_contract_compatibility.py`](../tests/test_contract_compatibility.py): frozen public v1 keys.
- [`test_security_and_exceptions.py`](../tests/test_security_and_exceptions.py): authorization, local origin, output escaping, mismatch and scenario assets.
- [`App.test.tsx`](../apps/web/src/App.test.tsx): labels, permission state, service board and URL task state.

Run all checks:

```bash
make check
```

## 6. Make a bounded first change

Add a synthetic `request_channel` field with values `branch`, `operations-file`, or `customer-portal`.

Keep the change bounded:

1. add it to `PaymentCreate` and `PaymentRecord`;
2. persist it in the payment store — decide what value the teller-import rows report without rewriting them;
3. include it in the request hash and `payment.created.v1` payload;
4. display it in the docket facts;
5. add one API test proving a changed channel conflicts under the same idempotency key;
6. confirm the frozen-contract and legacy tests still pass, then update the request sequence diagram and service catalog.

Do not introduce Kafka, cloud resources, a new service, or a real customer channel for this first change.

## 7. Understand ownership before large changes

Read:

- [Service catalog](service-catalog.md)
- [Failure and idempotency model](failure-model.md)
- [Ownership and handoff](ownership-and-handoff.md)
- [Curriculum map](curriculum-map.md)
- [ADRs](adr/README.md)
- [Architecture views](architecture/README.md)
- [Solo insurance evidence handoff](insurance-handoff.md), whose recorded producer bytes and six evidence digests are technically accepted while broader payment-domain adoption remains untested

## 8. Troubleshooting

- Port occupied: set `API_PORT`, `WEB_PORT`, `LEDGER_PORT`, `RECONCILIATION_PORT` or `BUS_PORT` to task-owned free ports. Do not stop an unknown listener.
- One red process on the service board: [degraded-service runbook](runbooks/service-degraded.md).
- UI loads but API fails: use `make dev`, verify the printed URLs, and inspect the terminal JSON log.
- Stale synthetic state: `make reset`.
- Permission error: choose the role named by the action; the server always rechecks it.
- Payment stuck: [stalled-payment runbook](runbooks/payment-stalled.md).
- Graph or onboarding stale: run the freshness check described in [Generated artifact freshness](freshness.md).
