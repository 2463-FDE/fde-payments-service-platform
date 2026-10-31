# ADR-0001: Compose bounded services locally

- Status: partially superseded by [ADR-0004](ADR-0004-process-separation.md) — the ownership model stands; the single-process composition does not
- Date: 2026-10-30

## Context

Teams need real payment, ledger and reconciliation ownership without a mandatory container stack or a network-service zoo on day one.

## Decision

Run one FastAPI composition root while keeping service code, state stores, repositories, outboxes and handlers separate. Each boundary owns its SQLite database.

## Consequences

- The first run is small and deterministic.
- Teams can assign ownership and evolve one boundary independently.
- Process isolation, network failure and distributed deployment are not proven.
- A later split must preserve contracts and idempotency rather than merely moving files behind ports.
