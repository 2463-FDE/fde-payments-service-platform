# ADR-0004: Split the composition into four local processes

- Status: accepted
- Date: 2026-10-30
- Supersedes the single-process part of [ADR-0001](ADR-0001-local-service-composition.md); the ownership model it defined stands.

## Context

The single-process composition proved ownership and idempotency but could not show a service actually failing while its siblings keep working, a restart catching up from durable work, or a network contract that cannot be refactored away by an import. Teams in Weeks 6-10 modernize exactly those seams.

## Decision

Run the payment gateway, ledger, reconciliation and event-bus fixture as four task-owned loopback processes. Each keeps its own SQLite store and outbox and exposes a versioned local HTTP contract (`/api/*` v1 public, `/internal/v1/*`, `/bus/v1/*`). The in-process pump is replaced by per-service workers that relay their outbox to the bus and poll their own subscription with leases, redelivery and dead letters. A small launcher (`scripts/launch_platform.py`) owns start order, health waits and single-service restarts; it is deliberately not a general orchestrator.

## Consequences

- Partial failure, restart recovery and interrupted delivery are now executable and tested with real processes (`tests/test_process_separation.py`).
- The public v1 contract becomes a genuine compatibility obligation: the gateway must aggregate siblings and degrade honestly instead of changing shapes.
- At-least-once delivery is real: consumers must stay idempotent under redelivery, not just under replay.
- Four processes cost more to start and diagnose than one; the launcher, service board and runbooks carry that cost on purpose.
- The bus fixture remains SQLite over HTTP, not Kafka. Delivery semantics are honest, broker evidence is not claimed, and CR-006 stays unsolved.
