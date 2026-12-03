# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated by the implementation brief: a TypeScript React/Vite interface, Python/FastAPI application services, and local SQLite stores. The core journey runs without Docker, cloud credentials, model credentials, or hosted services.

## Users

- Primary: a team of two or three FDE learners taking ownership of payment initiation, ledger, and reconciliation boundaries during Weeks 6-10.
- Secondary: instructors and reviewers who need to inspect deterministic evidence, failure behavior, ownership, and handoff readiness without accessing production systems.

These users work only with fictional organizations, people, accounts, payment records, and scenarios.

## Product Purpose

Morrowfield Payment Control is the fictional operations workbench for a regional bank. It lets a team initiate a synthetic payment, follow its idempotent event trail into a balanced ledger, reconcile it against a synthetic clearing record, and diagnose a controlled exception.

Success means a new team can run the full journey locally, explain each service boundary, reproduce a failure, locate the evidence, and identify a bounded first change.

## Positioning

The product keeps one payment's causal proof in view from request to ledger and clearing outcome. The local event fixture exposes attempts, retries, and replay limits instead of pretending to be Kafka or hiding asynchronous behavior behind a success screen.

## Operating Context

Learners work from a bank-operations style control desk with a payment form, event history, ledger journal, reconciliation outcome, exception queue, and week-specific change briefs. They use deterministic seed data, local service stores, API tests, ADRs, runbooks, and generated code maps as evidence.

## Capabilities and Constraints

- Initiate a synthetic ACH-style payment with a required idempotency key.
- Reject a reused key when the request payload changes.
- Post a balanced two-line journal exactly once per source event.
- Match or flag a synthetic clearing record and project the final payment state.
- Inject a deterministic one-time ledger timeout or clearing amount mismatch.
- Authorize every server action through explicit local demo roles. Demo headers are teaching scaffolding, not production authentication.
- Keep AWS, GCP, Both, Kafka, Neo4j, Terraform, Ansible, and hosted observability as later optional learning paths. Local fixtures are not evidence those systems ran.
- Never send email, provision infrastructure, contact production, or require containers for first-days execution. Model calls start in Week 6 and go only through the FDE program gateway with the learner's own key ([model access](docs/model-access.md)); the first-days path needs no key.
- Inferred from the autonomous implementation brief: the framework and local stack above are delegated choices; no human selection round was available in this worker session.

## Brand Commitments

Morrowfield Regional Bank, Morrowfield Payment Control, every person, account, transaction, message, and scenario are fictional and synthetic. Product copy is direct, operational, and evidence-led. It must not imply a real LTM client, real bank deployment, or completed production readiness.

## Evidence on Hand

- Private curriculum authority: the accepted eight-page LTIM FDE v3 PDF with SHA-256 `1792ba5c20a62fdd1e83463d9032d129ee644e58b220129b2f736f5fb863ed7e`. The PDF is not part of this repository.
- Official first-party alignment sources checked during implementation are recorded in `docs/source-alignment.md`.
- No real client records, learner submissions, testimonials, production metrics, logos, or deployment evidence are available or permitted.

## Product Principles

1. Show the evidence chain, not a decorative dashboard.
2. Make retries and idempotency inspectable.
3. Keep service ownership narrow enough for a team of two or three.
4. Separate implemented local behavior from simulation, learner work, and future integrations.
5. Leave every change request genuinely unsolved while keeping the inherited baseline believable and runnable.

## Accessibility & Inclusion

Meet WCAG 2.2 AA expectations for contrast, keyboard operation, visible focus, semantic status, reduced motion, 44px touch targets, 320px layouts, and browser zoom at 200%. Do not rely on color alone for payment or reconciliation state.
