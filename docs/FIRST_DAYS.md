# First days in Morrowfield Payment Control

This guide is consumable without Understand Anything or Archify.

## 1. Prove the local identity

```bash
make setup
make run
```

Before opening the app, confirm the listener belongs to this repository:

```bash
curl -sS http://127.0.0.1:8461/api/health
```

Expected identity fields:

- `application`: `Morrowfield Payment Control`
- `mode`: `synthetic-local-only`
- `eventTransport`: `sqlite-fixture-not-kafka`

Then open <http://127.0.0.1:8461>.

## 2. Follow one payment

Use the default form values and choose **Clear normally**.

The request path is:

1. [`PaymentForm.tsx`](../apps/web/src/components/PaymentForm.tsx) sends `POST /api/payments` with a local role and idempotency key.
2. [`api.py`](../src/payments_platform/api.py) validates role and input, then calls the payment service.
3. [`payments/service.py`](../src/payments_platform/payments/service.py) normalizes the request and hashes its business payload.
4. [`payments/repository.py`](../src/payments_platform/payments/repository.py) reserves funds and writes the payment plus outbox in one transaction.
5. [`events/relay.py`](../src/payments_platform/events/relay.py) copies the outbox event to the local fixture.
6. [`events/pump.py`](../src/payments_platform/events/pump.py) dispatches the event.
7. [`ledger/service.py`](../src/payments_platform/ledger/service.py) writes one balanced journal and emits `ledger.posted.v1`.
8. [`reconciliation/service.py`](../src/payments_platform/reconciliation/service.py) creates and compares the synthetic clearing record.
9. The payment projection consumes the final event and updates the operator-visible state.

Open **Proof lane** and match those steps to the visible event, journal and clearing evidence.

## 3. Inspect state outside the UI

```bash
PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
```

The files under `.local` are disposable synthetic state:

- `payments.sqlite3`
- `ledger.sqlite3`
- `reconciliation.sqlite3`
- `events.sqlite3`

Reset them with `make reset`. Never commit `.local`.

## 4. Reproduce both failure paths

### Retry

Initiate a payment with **Ledger times out once**. The first event attempt enters `retry` and no journal exists. Advance the retry from Proof lane. Verify a journal appears once and the event attempt count becomes two.

### Exception

Initiate a payment with **Clearing amount mismatch**. The payment becomes `exception`. Switch to **Reconciliation analyst**, open **Exceptions**, and resolve it with a synthetic note.

Read [the failure model](failure-model.md) and [the stalled-payment runbook](runbooks/payment-stalled.md) before changing retry or replay behavior.

## 5. Locate tests

- [`test_payment_journey.py`](../tests/test_payment_journey.py): happy path, idempotency, retry and replay.
- [`test_security_and_exceptions.py`](../tests/test_security_and_exceptions.py): authorization, local origin, output escaping, mismatch and scenario assets.
- [`App.test.tsx`](../apps/web/src/App.test.tsx): labels, permission state and URL task state.

Run all checks:

```bash
make check
```

## 6. Make a bounded first change

Add a synthetic `request_channel` field with values `branch`, `operations-file`, or `customer-portal`.

Keep the change bounded:

1. add it to `PaymentCreate` and `PaymentRecord`;
2. persist it in the payment store;
3. include it in the request hash and `payment.created.v1` payload;
4. display it in the docket facts;
5. add one API test proving a changed channel conflicts under the same idempotency key;
6. update the request sequence diagram and service catalog.

Do not introduce Kafka, cloud resources, a new service, or a real customer channel for this first change.

## 7. Understand ownership before large changes

Read:

- [Service catalog](service-catalog.md)
- [Ownership and handoff](ownership-and-handoff.md)
- [Curriculum map](curriculum-map.md)
- [ADRs](adr/README.md)
- [Architecture views](architecture/README.md)
- [Solo insurance evidence handoff](insurance-handoff.md), whose recorded producer bytes and six evidence digests are technically accepted while broader payment-domain adoption remains untested

## 8. Troubleshooting

- Port occupied: set `API_PORT` and `WEB_PORT` to task-owned free ports. Do not stop an unknown listener.
- UI loads but API fails: use `make dev`, verify both printed URLs, and inspect the terminal JSON log.
- Stale synthetic state: `make reset`.
- Permission error: choose the role named by the action; the server always rechecks it.
- Payment stuck: use [the stalled-payment runbook](runbooks/payment-stalled.md).
- Graph or onboarding stale: run the freshness check described in [Generated artifact freshness](freshness.md).
