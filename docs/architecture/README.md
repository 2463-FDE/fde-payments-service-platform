# Architecture views

Start with the [system overview](system-overview.html), then open only the view needed for the task.

| View | Question answered | Static fallback |
| --- | --- | --- |
| [System overview](system-overview.html) | What is implemented and where are the service boundaries? | This page, below |
| [Payment request sequence](payment-sequence.html) | What happens from POST through reconciliation and response projection? | [Failure model](../failure-model.md) |
| [Local data model](local-data-model.html) | Which service owns each table and key? | [Service catalog](../service-catalog.md) |
| [Payment lifecycle](payment-lifecycle.html) | Which business and retry states can one payment enter? | [Failure model](../failure-model.md) |
| [Stalled-payment diagnosis](stalled-payment-diagnosis.html) | How does an operator find and safely recover a failure? | [Runbook](../runbooks/payment-stalled.md) |

## Portable overview

```text
React workbench
  -> FastAPI composition root
       -> payment service -> payments.sqlite3 + payment outbox
       -> ledger service -> ledger.sqlite3 + ledger outbox
       -> reconciliation service -> reconciliation.sqlite3 + reconciliation outbox
       -> outbox relay -> events.sqlite3 -> event pump -> bounded handlers
```

The process boundary is intentionally small. The service and data ownership boundaries are real in code. Kafka, cloud services, separate deployments and hosted observability are planned learner work, not implemented nodes.

## Provenance and regeneration

Archify candidate JSON, source references, receipts and reproducible commands are stored beside the generated HTML under `docs/architecture/sources` and `docs/architecture/evidence`. Learners do not need Archify to open the HTML or use the fallback docs.
