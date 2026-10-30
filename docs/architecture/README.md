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

The machine-readable [manifest](manifest.json) lists every HTML artifact, candidate and receipt. Archify candidate JSON and code line references live under `docs/architecture/sources`; finalize and browser-check receipts live under `docs/architecture/evidence`.

The project has no origin remote. For evidence validation only, generation used a clean ignored clone pinned to commit `a9b87a2ae039003aa36f8cece13d4fd45bd0d464` and assigned the non-resolving local-only identity `https://example.invalid/fde-payments-service-platform.git`. No fetch, push or remote repository was created.

All five automated finalize pipelines passed validation, delivery, strict artifact checking and browser checking. Their original separate browser contexts are unverified for pre-navigation ownership and deny enforcement because process-specific receipts were not retained, so they are not used for that local-only safety claim.

Each unchanged HTML artifact was subsequently browser-checked again in a fresh Archify Chrome process after a unique pre-navigation `.invalid` denial, with the effective launch routed through the task-owned deny-only proxy. The new browser-check and guarded-context receipts are in each artifact's `evidence/*/guarded-review-1/` directory and are indexed by the manifest. They were not separately perceptually reviewed. The lifecycle receipt carries one advisory resolved crossover; it is disclosed in the manifest. Learners do not need Archify to open the HTML or use the fallback docs.
