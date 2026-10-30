# CR-006: Real event transport and delivery evidence

Source asset: [`fixtures/change-briefs/week-06-eventing.json`](../../fixtures/change-briefs/week-06-eventing.json).

## Learner objective

Add a Kafka-backed transport profile without removing the deterministic fixture. Preserve the payment API and prove producer and consumer idempotency under redelivery.

## Required decisions

- topic and key strategy;
- partitioning and ordering requirements;
- serialization and compatibility policy;
- retry, dead-letter and replay policy;
- backpressure and token-budget-aware consumer behavior where later AI processing is added;
- trace propagation and ownership of lag alerts.

## Minimum evidence

A broker actually runs, a duplicate is delivered, one journal remains, lag or throughput is measured under stated conditions, and a broker or consumer failure is diagnosed. A fixture test or architecture diagram alone is not Kafka evidence.
