# Source and curriculum alignment

Checked: **2026-10-30 UTC**.

## Authoritative curriculum source

The private source authority is the accepted eight-page `RevaturePro | LTIM FDE v3.pdf`, verified during implementation at SHA-256:

`1792ba5c20a62fdd1e83463d9032d129ee644e58b220129b2f736f5fb863ed7e`

The PDF is not copied, quoted at length, or committed. This repository maps its Week 6-10 work as follows:

| Week | Verified curriculum position | Repository application |
| --- | --- | --- |
| 6 | Kafka and event-driven AI pipelines: topics, partitions, delivery semantics, retries, dead letters, consumers, backpressure, idempotency, lag, trace headers | Transactional outbox and SQLite event fixture establish a runnable seam; CR-006 requires real Kafka evidence |
| 7 | Terraform, AWS/GCP providers, state, modules, Ansible, CI/CD plan discipline, teardown | Planned AWS/GCP/Both maps only; CR-007 owns real configuration and plan-only evidence |
| 8 | OpenTelemetry, traces/metrics/logs, context propagation, SLOs, alerts, guardrails, failure drills | Local trace IDs and structured logs are baseline evidence; CR-008 owns OTel and SRE work |
| 9 | Threat modeling, RBAC, least privilege, privacy, secrets, cross-cloud identity, scanning and red-team work | Server-side demo roles and output handling form a bounded baseline; CR-009 owns hardened identity and audit |
| 10 | Rollout, ambiguity resolution, regression/performance/observability checks, rollback, ADR consolidation and handoff | CR-010 requires the reversible cutover and final evidence package |

Weeks 1-5 belong to the solo insurance brownfield. This team project inherits the form of ADRs, evaluation evidence, graph patterns, and handoff discipline through a data-free manifest. It does not copy insurance records or claim that cross-repository compatibility has already run.

## Current official first-party LTM sources

Bounded unauthenticated HTTP reads were used. No public-site browser session was used.

1. [LTM Banking](https://www.ltm.com/industries/banking)
   - The page states that LTM supports banking modernization and lists payments as an offering.
   - It also states relationships with regional banks. This supports a fictional regional-bank teaching context, not a claim that Morrowfield is a client.
2. [LTM Cards and Payments](https://www.ltm.com/industries/banking/cards-payments-industry)
   - The page describes cards and payments modernization, resilient payment platforms, real-time payment enablement, fraud and intelligent payment insights.
   - This supports payment-service alignment, not historical provenance for this repository.
3. [LTM Banking Transformation Practice](https://www.ltm.com/industries/banking/digital-transformation-in-banking)
   - The page describes banking and payments modernization, cloud journeys, platform renovation, architecture, integration, testing, migration and managed support.
   - This supports the later IaC, migration, operational-readiness and handoff teaching path.
4. [LTM instant-payment architecture case study](https://www.ltm.com/insights/case-studies/case-study-banking-2025)
   - The public case study discusses modernization, service-oriented boundaries, Kafka-style eventing, cloud data platforms, security and payment observability for an unnamed global bank.
   - It is used only to confirm that these service concerns are within LTM's published payment-modernization work. No client details, results, or claims are transferred into Morrowfield.

## Product-truth boundary

- Morrowfield Regional Bank and every associated record are fictional.
- Official source metrics and client counts are not reused as starter evidence.
- No individual in a change brief represents a real person.
- No statement in this repository implies production deployment, client acceptance, or LTM authorship of the fictional system.
