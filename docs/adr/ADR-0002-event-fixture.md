# ADR-0002: Use transactional outboxes and an explicit event fixture

- Status: accepted
- Date: 2026-10-30

## Context

Week 6 requires event-driven reasoning, but first-days use cannot require Kafka or Docker and the starter must not fake broker evidence.

## Decision

Each service writes state and outbox in one local transaction. A relay copies rows into an append-oriented SQLite event fixture. The pump records attempts, retry, dead letter, delivery and replay metadata.

## Consequences

- The baseline can exercise duplicate delivery and consumer idempotency.
- The fixture is inspectable and deterministic.
- It has no partitions, offsets, broker consensus, consumer groups, schema registry, cross-process delivery or lag semantics.
- CR-006 must add a real broker profile while retaining the fixture for tests.
