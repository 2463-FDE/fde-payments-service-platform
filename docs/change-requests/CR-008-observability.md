# CR-008: OpenTelemetry and reliability diagnosis

Source asset: [`fixtures/change-briefs/week-08-observability.json`](../../fixtures/change-briefs/week-08-observability.json).

## Learner objective

Instrument the HTTP and event path with OpenTelemetry, trace a payment that stalls between ledger and reconciliation, and define an SLO and alert that separate recoverable delay from customer-impacting backlog.

## Required decisions

- span boundaries and event links;
- low-cardinality metrics;
- HTTP and Kafka context propagation;
- SLO window and alert threshold;
- circuit breaker or graceful-degradation behavior;
- retention and cost per span.

## Minimum evidence

A trace spanning the services, metrics and structured logs that support the diagnosis, an alert proven by a controlled failure, recovery evidence and an updated runbook. Local trace IDs alone are not OpenTelemetry evidence.

## Intake pipeline

Also trace one document from its event through each agent step, the model call and the store; add an intake SLO (time to a filed document), an extraction-quality signal and cost per document; and drill a model timeout or limit where the pipeline defers work rather than dropping it. Span attributes carry no document text, customer names or keys.
