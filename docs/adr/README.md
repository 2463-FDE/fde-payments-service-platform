# Architecture decision records

- [ADR-0001: compose bounded services locally](ADR-0001-local-service-composition.md) — single-process part superseded by ADR-0004
- [ADR-0002: use transactional outboxes and an explicit event fixture](ADR-0002-event-fixture.md)
- [ADR-0003: keep demo authority obvious and server-enforced](ADR-0003-demo-authorization.md)
- [ADR-0004: split the composition into four local processes](ADR-0004-process-separation.md)
- [ADR-0005: carry the teller-import history as a frozen compatibility obligation](ADR-0005-teller-import-compatibility.md)
- [ADR-0006: adapt portable insurance evidence without coupling the domains](ADR-0006-insurance-evidence-applicability.md)

Later teams add ADRs for Kafka transport, cloud placement, telemetry, hardened identity and rollout. Existing decisions may be superseded, but the reason and evidence stay in the record.
