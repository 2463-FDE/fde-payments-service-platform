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

## Part 2: document intake

A business customer uploads supporting documents for a reconciliation exception. The upload publishes a document event, and agent workers on Claude Haiku (through the FDE program gateway, see [model access](../model-access.md)) sanitize the document, extract its fields, check them against the payment and ledger record, and file it in a store only that customer can read. Low confidence goes to the human exception queue.

Synthetic inputs and the starting eval set are in [`fixtures/intake-documents/`](../../fixtures/intake-documents/manifest.json): two PDFs, two scans (one deliberately unreadable) and one note carrying an embedded instruction.

Required decisions: the document event schema, the agent split, the confidence threshold that sends work to a person, and how the store enforces one customer per read.

Minimum evidence: one scan and one PDF filed end to end, a redelivered event that files nothing twice, a cross-customer read that fails, and stated extraction accuracy on the manifest's expected fields. Tests use a scripted fake model and need no key.
