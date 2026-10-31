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
React workbench -> payment gateway :8461 -> payments.sqlite3 + outbox
                         |
                         v
                 event fixture :8465 -> events.sqlite3 + leased deliveries
                         |
             +-----------+-----------+
             v                       v
      ledger :8463             reconciliation :8464
      ledger.sqlite3           reconciliation.sqlite3
      + outbox                  + outbox
```

The four loopback processes and their versioned HTTP seams are implemented. Each process owns one SQLite file and its transaction boundary. The transport remains a SQLite-backed event fixture, not Kafka; cloud placement, hosted telemetry and hardened identity remain learner work.

## Provenance and regeneration

The machine-readable [manifest](manifest.json) lists every HTML artifact, candidate and receipt. Archify candidate JSON and code line references live under `docs/architecture/sources`; finalize and browser-check receipts live under `docs/architecture/evidence`.

The project has no origin remote. Evidence validation reused the existing ignored evidence clone, advanced from this local worktree to implementation commit `ba00203521aa1a78446f12d136a661a9de9f36f5`, with the non-resolving local-only identity `https://example.invalid/fde-payments-service-platform.git`. No external fetch, push or remote repository access occurred.

All five finalize pipelines passed candidate validation, deterministic delivery, strict artifact checking and automated browser checking. Every browser launch used a task-owned Chrome wrapper, a unique pre-navigation `.invalid` denial and the deny-only proxy on `127.0.0.1:18469`; artifact-bound browser receipts and guarded-context receipts are indexed by the manifest under `evidence/*/depth-1/`.

No perceptual visual-review claim is made. Automated advisories remain disclosed in the finalize receipts for the system-overview routes, one ERD detour and one lifecycle crossover. Learners do not need Archify to open the portable HTML or use the fallback docs.
