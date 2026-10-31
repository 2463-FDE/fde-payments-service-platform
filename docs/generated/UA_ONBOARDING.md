# Morrowfield Payment Control onboarding guide

> Generated from `.ua/knowledge-graph.json`, source-bound to commit `29331787c971d74354f5eee9e8b685df480b63ad`. The graph covers **136 analyzed files, 297 nodes, 598 relationships, 10 architecture layers, and 12 tour steps**.
>
> Freshness at generation: the graph matched the clean implementation commit; later differences are generated graph and onboarding outputs only.

## Project Overview

Morrowfield Payment Control is a synthetic, local payment-operations platform for brownfield-modernization practice. It lets a learner initiate an ACH-style payment, inspect durable event custody, verify a balanced ledger journal, compare synthetic clearing evidence, recover controlled failures, resolve a reconciliation exception, and preserve frozen teller-import compatibility.

The implemented backend is **four independently runnable loopback processes**, not a single in-process modular monolith:

| Process | Default port | Ownership | Persistent state |
| --- | ---: | --- | --- |
| Payment gateway | 8461 | Public v1 API, web assets, accounts, reservations, idempotency, payment projection, teller history | `payments.sqlite3` and the payment outbox |
| Ledger service | 8463 | One balanced journal per payment and duplicate-event handling | `ledger.sqlite3` and the ledger outbox |
| Reconciliation service | 8464 | Synthetic clearing comparison, exceptions, and analyst resolution | `reconciliation.sqlite3` and the reconciliation outbox |
| Event-bus fixture | 8465 | Event identity, fan-out, leases, retries, dead letters, acknowledgement, and replay audit | `events.sqlite3` |

The React workbench is served by the gateway for `make run`; a separate Vite process is available on port 8462 for `make dev`. Processes communicate through versioned loopback HTTP contracts. There are no cross-store transactions: each business service commits owned state and an outbox row in its own SQLite transaction, then a worker relays the event to the fixture.

### Technology

- **Backend:** Python 3.11+, FastAPI, Pydantic, Uvicorn, SQLite
- **Frontend:** TypeScript, React, Vite
- **Verification:** Pytest, coverage, Vitest, Testing Library, Ruff, strict TypeScript
- **Contracts:** JSON Schema, frozen public-v1 key manifests, deterministic synthetic fixtures
- **Operations:** Make and Python launch/reset/inspection scripts
- **Documentation:** Markdown and source-controlled architecture specifications

### First run

```bash
make setup
make run
```

Open <http://127.0.0.1:8461>. For frontend development, run `make dev` and open <http://127.0.0.1:8462>.

Useful checks:

```bash
make check
make test-python
make test-web
PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
```

## Claim Boundaries

These boundaries are part of the architecture, not optional wording:

1. **Synthetic and local only.** The bank, users, accounts, payments, clearing records, failures, and history are fictional. Nothing here proves a production deployment or client engagement.
2. **Four independently runnable loopback processes.** The gateway, ledger, reconciliation service, and event fixture can be started, omitted, stopped, and restarted separately. They are not remote production services.
3. **Separate stores and outboxes.** Payment, ledger, and reconciliation own separate SQLite stores and transactional outboxes; the event fixture owns its separate SQLite delivery store. No cross-store transaction exists.
4. **The event fixture is not Kafka.** It is SQLite-backed and HTTP-polled. It demonstrates deterministic at-least-once delivery, leases, retry, dead-letter, and replay behavior, but not partitions, consumer-group rebalancing, broker replication, schema-registry operation, or Kafka failure modes.
5. **Local logs are not OpenTelemetry.** JSON logs, trace identifiers, and context propagation are useful local diagnostics. They are not an OpenTelemetry collector, trace backend, metrics platform, SLO, or hosted observability proof.
6. **Infrastructure profiles provision nothing.** `infra/profiles/*.json` and their schema are planning artifacts. They create no AWS, GCP, multi-cloud, Terraform, Ansible, remote-state, credential, or hosted-eventing evidence.
7. **Demo roles are not production identity.** `X-Demo-Role`, localhost-origin checks, and the shared internal token are enforced teaching scaffolds, not a production authentication or workload-identity design.
8. **Insurance compatibility remains `example-only-not-tested`.** The immutable handoff contract, recorded producer bytes, named evidence digests, and local payment-domain applicability review passed. Four portable patterns were accepted with payment-owned evidence and one relationship-export pattern was deferred. No cross-project runtime integration was performed, so broader compatibility remains untested.
9. **Frozen teller history is deliberate compatibility debt.** The 1996 records do not transition, emit events, or get rewritten. Their historical shapes and known inconsistency must remain visible.
10. **Archify outputs have a separate provenance boundary.** Generated architecture HTML and delivery/finalize/guarded-context/browser-check receipts are excluded from graph analysis. `docs/architecture/manifest.json` indexes those artifacts and their provenance. The graph analyzes the architecture source JSON files, architecture README, and manifest—not the generated HTML or receipt bodies.

## Architecture Layers

### 1. Web Workbench

The React custody-docket interface presents payment creation, recent dockets, process health, exception work, change briefs, and a Proof Lane that correlates events, journals, reconciliation, outages, retries, replay, and legacy evidence.

**Key files:** `apps/web/src/App.tsx`, `apps/web/src/api.ts`, `apps/web/src/models.ts`, `apps/web/src/components/ProofLane.tsx`, `apps/web/src/styles.css`.

### 2. API and Client Boundaries

FastAPI entry points expose the public gateway and three internal HTTP boundaries. Shared middleware applies internal-token checks and request tracing; the public gateway applies localhost and demo-role rules. The stdlib branch terminal protects the frozen v1 consumer boundary.

**Key files:** `src/payments_platform/api.py`, `src/payments_platform/bus/app.py`, `src/payments_platform/ledger/app.py`, `src/payments_platform/reconciliation/app.py`, `src/payments_platform/security.py`, `clients/branch_terminal.py`.

### 3. Application Services

Payment, ledger, and reconciliation services own business decisions. Runtime and worker components coordinate bounded settlement cycles, outbox relay, event polling, acknowledgements, failures, and sibling-service calls.

**Key files:** `src/payments_platform/payments/service.py`, `src/payments_platform/ledger/service.py`, `src/payments_platform/reconciliation/service.py`, `src/payments_platform/runtime.py`, `src/payments_platform/shared/worker.py`.

### 4. Data and Event Persistence

Each process owns its data. Repositories enforce idempotency and transactional state changes; shared database helpers define reusable outbox behavior; the fixture store owns subscription delivery state, leases, retry, dead-letter, and replay audit.

**Key files:** `src/payments_platform/payments/repository.py`, `src/payments_platform/ledger/repository.py`, `src/payments_platform/reconciliation/repository.py`, `src/payments_platform/bus/store.py`, `src/payments_platform/shared/db.py`.

### 5. Shared Platform Support

Configuration, timestamps, text safety, package boundaries, local logging, and tracing helpers are shared without collapsing service ownership. Four database paths and sibling URLs remain explicit configuration.

**Key files:** `src/payments_platform/config.py`, `src/payments_platform/observability.py`, `src/payments_platform/shared/service_app.py`, `src/payments_platform/shared/text.py`.

### 6. Contracts and Synthetic Fixtures

Versioned event schemas, payment request rules, frozen response shapes, Week 6–10 change briefs, and the insurance evidence contract make compatibility and learning constraints machine-checkable.

**Key files:** `contracts/events/*.schema.json`, `contracts/public/v1/*.frozen.json`, `contracts/payment-create.schema.json`, `fixtures/change-briefs/*.json`, `handoff/insurance-evidence.schema.json`.

### 7. Verification

Backend and frontend suites cover payment journeys, real process separation, service outages, durable recovery, event-store semantics, legacy compatibility, role enforcement, text safety, accessibility safeguards, and workbench behavior.

**Key files:** `tests/test_payment_journey.py`, `tests/test_process_separation.py`, `tests/test_service_boundaries.py`, `tests/test_contract_compatibility.py`, `apps/web/src/App.test.tsx`.

### 8. Local Operations and Infrastructure Planning

Make targets and scripts set up, launch, reset, inspect, validate, and isolate the local environment. Cloud profiles record possible future placement and required evidence but intentionally apply nothing.

**Key files:** `Makefile`, `scripts/launch_platform.py`, `scripts/dev.py`, `scripts/reset_demo.py`, `scripts/inspect_state.py`, `infra/README.md`.

### 9. Project Configuration

Python packaging, coverage, lint, environment, npm, Vite, and TypeScript configuration define a reproducible local toolchain.

**Key files:** `pyproject.toml`, `.env.example`, `apps/web/package.json`, `apps/web/vite.config.ts`, `apps/web/tsconfig*.json`.

### 10. Architecture and Product Documentation

Product guidance, ADRs, runbooks, architecture sources, QA records, handoff rules, and future change requests explain both implemented behavior and explicit non-claims.

**Key files:** `README.md`, `PRODUCT.md`, `docs/FIRST_DAYS.md`, `docs/service-catalog.md`, `docs/failure-model.md`, `docs/adr/`, `docs/runbooks/`, `docs/architecture/`.

## Key Concepts

### Process ownership over shared convenience

The services share helper code, but they do not share business persistence. The gateway owns payment state, ledger owns journals, reconciliation owns clearing decisions, and the fixture owns deliveries. Sibling data is obtained through HTTP and may be pending or unavailable; it must not be silently replaced by direct database reads.

### Transactional outbox and at-least-once delivery

Payment acceptance writes the payment and `payment.created.v1` outbox row atomically. Ledger posting writes the journal and `ledger.posted.v1` atomically. Reconciliation records its result and emits the matching outcome event. Workers relay durable rows to the fixture, lease subscribed deliveries, invoke handlers, and acknowledge or reject them.

At-least-once delivery means duplicates are expected. Correctness comes from deterministic event identity plus consumer-owned business idempotency—not from assuming one transport attempt.

### Idempotent payment intent

The payment service normalizes untrusted input and derives a canonical request hash. Reusing the same idempotency key with the same intent returns the original result; reusing it with changed intent is a conflict. Any new request field that changes business intent must participate in this hash.

### Exactly-once ledger effect

A source event may be redelivered or replayed, but the ledger must still own only one journal per payment. Balanced debit and credit lines are the accounting invariant; transport replay is evidence, not permission to duplicate the business effect.

### Separate business and delivery states

Payment state, event-delivery state, journal existence, reconciliation state, and dependency availability are related but not interchangeable. A payment can remain accepted while a sibling is down; a delivery can be retryable without a journal; a frozen legacy payment can correctly have no event chain.

### Frozen compatibility

The public v1 manifests preserve fields consumed by the branch terminal. Additive evolution may be safe; renaming or removing frozen fields is not. Teller-import data has separate immutable obligations: no event publication, no state rewrite, preserved historical totals, and preserved visible inconsistency.

### Evidence-first operations

The UI and runbooks direct operators to classify evidence before acting: confirm payment identity, inspect process health, distinguish unavailable from empty data, inspect delivery attempts, then choose restart, retry, replay, resolution, or escalation. Blind replay is not the default recovery action.

### Server-authoritative local roles

The browser may hide actions, but the server remains authoritative. Operators initiate/retry/replay, reconciliation analysts resolve exceptions, and auditors read. This is deliberately narrow local authorization, not identity proof.

### Future work is not inherited capability

The Week 6–10 change briefs and change requests define evidence required for Kafka, infrastructure as code, OpenTelemetry/SRE, hardened identity, and rollout. Their presence documents missing work; it does not implement that work.

### Commit-bound generated knowledge

The graph describes one exact implementation commit. Architecture HTML and receipts have separate manifest provenance. Any later project-source drift requires graph regeneration before graph-derived onboarding claims are refreshed.

## Guided Tour

### 1. Project Overview

Read `README.md` and `PRODUCT.md`. Establish the synthetic product journey, four-process topology, intended users, implemented capabilities, and production-claim limits.

### 2. Process Ownership

Read `docs/adr/ADR-0004-process-separation.md`, `docs/service-catalog.md`, `scripts/launch_platform.py`, and `docs/architecture/sources/system-overview.architecture.json`. Learn process startup, ports, store ownership, versioned HTTP seams, and selective degraded-mode launch.

### 3. Gateway Acceptance

Follow `src/payments_platform/api.py` into `runtime.py`, `payments/models.py`, `payments/service.py`, and `payments/repository.py`. Trace role/input checks, canonical hashing, idempotency, reservation, transaction boundaries, first outbox write, and public response mapping.

### 4. Durable Event Custody

Read `shared/db.py`, `shared/worker.py`, `bus/app.py`, `bus/store.py`, and ADR-0002. Follow a durable outbox row through publish, subscription fan-out, lease, acknowledgement or rejection, retry, dead letter, and replay. Keep the fixture/Kafka boundary explicit.

### 5. Settlement Event Chain

Use `docs/architecture/sources/payment-sequence.sequence.json`, then read the ledger and reconciliation services and repositories. Follow `payment.created.v1` to one balanced journal, `ledger.posted.v1` to clearing comparison, and the outcome back to the gateway projection.

### 6. Data Compatibility Boundaries

Read the local-data-model source, frozen public manifests, ADR-0005, and `clients/branch_terminal.py`. Separate physical same-store relationships from logical cross-service identifiers, and modern live payments from frozen teller imports.

### 7. Failure and Recovery

Read `docs/failure-model.md`, `tests/test_service_boundaries.py`, `tests/test_process_separation.py`, `docs/runbooks/service-degraded.md`, and the stalled-payment workflow source. Observe backlog survival, lease redelivery, consumer dedupe, process restart, catch-up, and evidence-first diagnosis.

### 8. Workbench Evidence Flow

Read `apps/web/src/main.tsx`, `App.tsx`, `models.ts`, `api.ts`, and `components/ProofLane.tsx`. See how shared loading, role, task, selection, polling, and error state are coordinated and rendered as operational evidence.

### 9. Bounded Operator Actions

Read `PaymentForm.tsx`, `ServiceBoard.tsx`, `ExceptionQueue.tsx`, `security.py`, and ADR-0003. Compare UI affordances with server-side authorization and note why the demo-role header cannot support a production identity claim.

### 10. Executable Verification

Read the `Makefile`, `tests/test_payment_journey.py`, `tests/test_event_store.py`, `tests/test_contract_compatibility.py`, and `apps/web/src/App.test.tsx`. Run focused checks, then `make check`.

### 11. Future Evidence Boundaries

Read CR-006 through CR-009 and `infra/README.md`. Distinguish the implemented local baseline from future Kafka, cloud planning, OpenTelemetry, and hardened-identity acceptance evidence.

### 12. Learner Handoff

Finish with `docs/FIRST_DAYS.md`, `docs/curriculum-map.md`, `docs/ownership-and-handoff.md`, `ChangeBriefs.tsx`, and CR-010. Then read `docs/insurance-handoff.md` and ADR-0006 to understand the difference between validated evidence bytes, local pattern applicability, and untested runtime compatibility.

## File Map

The following map covers all 136 file-level nodes in the graph. Complexity labels are graph classifications, not defect ratings.

### Web Workbench

| File | Complexity | Purpose |
| --- | --- | --- |
| `apps/web/src/App.tsx` | complex | Application shell for role/task state, loading, polling, errors, selection, and view composition. |
| `apps/web/src/api.ts` | moderate | Typed browser client for payment, health, retry, replay, and reconciliation operations. |
| `apps/web/src/components/ChangeBriefs.tsx` | moderate | Expandable Week 6–10 exercises, constraints, evidence, ownership seams, and coaching. |
| `apps/web/src/components/ExceptionQueue.tsx` | moderate | Displays open mismatches and submits analyst resolution notes. |
| `apps/web/src/components/PaymentForm.tsx` | moderate | Role-aware synthetic payment initiation, simulations, idempotency keys, and feedback. |
| `apps/web/src/components/ProofLane.tsx` | complex | Correlates event custody, journals, reconciliation, outages, legacy data, retry, and replay. |
| `apps/web/src/components/RecentPayments.tsx` | moderate | Lists and selects current and legacy payment dockets. |
| `apps/web/src/components/ServiceBoard.tsx` | moderate | Shows four-process health, backlog, dead letters, degradation, and offline states. |
| `apps/web/src/components/StateMark.tsx` | simple | Maps domain states to consistent visual badges. |
| `apps/web/src/format.ts` | simple | Shared identifier, time, and state-label formatting. |
| `apps/web/src/main.tsx` | simple | Mounts the React application and shared stylesheet. |
| `apps/web/src/models.ts` | moderate | TypeScript contracts for roles, payments, events, journals, health, and evidence. |
| `apps/web/index.html` | simple | Vite shell, metadata, no-script fallback, root element, and module bootstrap. |
| `apps/web/src/styles.css` | complex | Responsive custody-docket design system and accessible interaction states. |
| `.hallmark/salt` | simple | Generated visual-design variant salt. |
| `.impeccable/design.json` | moderate | Palette, typography, motion, breakpoints, and component design rules. |

### API and Client Boundaries

| File | Complexity | Purpose |
| --- | --- | --- |
| `src/payments_platform/api.py` | complex | Public gateway API, local-origin and role enforcement, operations, health, and frozen response mappings. |
| `src/payments_platform/bus/app.py` | moderate | Internal fixture API for publish, poll, acknowledge, reject, replay, lease control, and diagnostics. |
| `src/payments_platform/ledger/app.py` | moderate | Ledger FastAPI composition, worker, tracing, repository, and journal queries. |
| `src/payments_platform/reconciliation/app.py` | moderate | Reconciliation FastAPI composition, worker, queries, and resolution workflow. |
| `src/payments_platform/security.py` | simple | Demo roles, header authorization, and localhost browser-origin boundary. |
| `src/payments_platform/shared/service_app.py` | simple | Shared internal-token and request-tracing FastAPI infrastructure. |
| `clients/branch_terminal.py` | moderate | Stdlib legacy client that enforces frozen public-v1 response keys. |

### Application Services

| File | Complexity | Purpose |
| --- | --- | --- |
| `src/payments_platform/ledger/service.py` | simple | Handles payment-created events and enforces balanced journal effects. |
| `src/payments_platform/reconciliation/service.py` | simple | Handles ledger-posted events and sanitizes exception resolution notes. |
| `src/payments_platform/payments/service.py` | moderate | Normalizes input, hashes intent, delegates creation, and applies event projections. |
| `src/payments_platform/runtime.py` | moderate | Gateway composition and bounded settlement-cycle orchestration. |
| `src/payments_platform/shared/worker.py` | complex | Reusable outbox relay, subscription polling, handler invocation, and ack/nack loop. |
| `src/payments_platform/shared/bus_client.py` | moderate | Synchronous fixture HTTP client and transport-error translation. |
| `src/payments_platform/shared/service_client.py` | moderate | Sibling-service HTTP client with internal token and error translation. |
| `src/payments_platform/change_briefs.py` | simple | Loads ordered synthetic change-brief fixtures. |

### Data and Event Persistence

| File | Complexity | Purpose |
| --- | --- | --- |
| `src/payments_platform/bus/store.py` | complex | Fixture subscriptions, leases, acknowledgement, retry, dead-letter, replay, and status aggregation. |
| `src/payments_platform/events/models.py` | simple | Immutable event-processing records and pump outcomes. |
| `src/payments_platform/ledger/models.py` | simple | Immutable double-entry models and computed totals. |
| `src/payments_platform/ledger/repository.py` | moderate | Idempotent journal persistence and atomic ledger outbox insertion. |
| `src/payments_platform/reconciliation/models.py` | simple | Immutable clearing comparison and resolution record. |
| `src/payments_platform/reconciliation/repository.py` | moderate | Clearing comparison, exception/match persistence, and outcome outbox insertion. |
| `src/payments_platform/payments/models.py` | moderate | Payment validation, states, simulations, accounts, and legacy metadata. |
| `src/payments_platform/payments/repository.py` | complex | Schema, seeds, teller history, transactional creation, outbox, projections, and statements. |
| `src/payments_platform/shared/db.py` | moderate | SQLite transaction management and reusable outbox helpers. |

### Shared Platform Support

| File | Complexity | Purpose |
| --- | --- | --- |
| `src/payments_platform/shared/clock.py` | simple | Millisecond UTC persistence and lease timestamps. |
| `src/payments_platform/shared/text.py` | simple | Untrusted-text normalization and HTML-safe display strings. |
| `src/payments_platform/__init__.py` | simple | Package version used by API metadata and health responses. |
| `src/payments_platform/config.py` | moderate | Environment settings, service URLs, worker controls, tokens, and four database paths. |
| `src/payments_platform/observability.py` | simple | Local JSON logs, trace IDs, logger setup, context, and timing—not OpenTelemetry. |
| `src/payments_platform/bus/__init__.py` | simple | Documents the bus package as a local SQLite fixture, not Kafka. |
| `src/payments_platform/events/__init__.py` | simple | Documents event-fixture scope and package boundary. |
| `src/payments_platform/ledger/__init__.py` | simple | Ledger bounded-service package marker. |
| `src/payments_platform/payments/__init__.py` | simple | Payment bounded-service package marker. |
| `src/payments_platform/reconciliation/__init__.py` | simple | Reconciliation bounded-service package marker. |
| `src/payments_platform/shared/__init__.py` | simple | Shared local-platform package marker. |

### Contracts and Synthetic Fixtures

| File | Complexity | Purpose |
| --- | --- | --- |
| `contracts/events/ledger-posted-v1.schema.json` | simple | Strict ledger-posted event contract. |
| `contracts/events/payment-created-v1.schema.json` | simple | Strict payment-created event contract. |
| `contracts/events/reconciliation-outcome-v1.schema.json` | simple | Shared matched/exception outcome contract. |
| `contracts/public/v1/event.frozen.json` | simple | Frozen event-row keys and legacy aggregate status vocabulary. |
| `contracts/public/v1/payment-detail.frozen.json` | simple | Frozen detail envelope, journal fields, and reconciliation fields. |
| `contracts/public/v1/payment.frozen.json` | simple | Frozen payment response keys and teller rendering semantics. |
| `fixtures/change-briefs/week-06-eventing.json` | simple | Future broker-transport evidence exercise. |
| `fixtures/change-briefs/week-07-iac.json` | simple | Plan-only cloud/IaC evidence exercise. |
| `fixtures/change-briefs/week-08-observability.json` | simple | Future OpenTelemetry/SRE evidence exercise. |
| `fixtures/change-briefs/week-09-hardening.json` | simple | Future production-shaped identity and security exercise. |
| `fixtures/change-briefs/week-10-handoff.json` | simple | Future reversible adapter rollout and operational handoff exercise. |
| `contracts/README.md` | simple | Contract ownership, evolution, and fixture-not-Kafka boundaries. |
| `contracts/payment-create.schema.json` | simple | Payment request validation schema. |
| `handoff/example-insurance-evidence.json` | simple | Shape-only synthetic example retaining `example-only-not-tested`. |
| `handoff/insurance-evidence.schema.json` | moderate | Versioned handoff contract with decisions, baselines, patterns, and SHA-256 evidence references. |

### Verification

| File | Complexity | Purpose |
| --- | --- | --- |
| `apps/web/src/App.test.tsx` | moderate | Workbench integration tests for permissions, creation, health, and navigation. |
| `apps/web/src/test/fixtures.ts` | moderate | Typed frontend data for four-process health and settled payment evidence. |
| `tests/conftest.py` | moderate | Deterministic in-process test harness and unavailable-service simulation. |
| `tests/test_contract_compatibility.py` | moderate | Frozen-key checks and live legacy-terminal compatibility. |
| `tests/test_legacy_teller_import.py` | moderate | Immutable 1996 seed, shape, totals, no-event, and inconsistency obligations. |
| `tests/test_service_boundaries.py` | moderate | Auth, outage, outbox, lease, dedupe, recovery, and health boundaries. |
| `apps/web/src/test/setup.ts` | simple | Testing Library DOM matcher setup. |
| `tests/test_event_store.py` | moderate | Fixture dedupe, lease ownership, ack, retry, dead-letter, and replay tests. |
| `tests/test_payment_journey.py` | moderate | Happy path, idempotency, timeout recovery, and replay-safe journal tests. |
| `tests/test_process_separation.py` | moderate | Real loopback processes, failure, restart, catch-up, and boundary evidence. |
| `tests/test_security_and_exceptions.py` | moderate | Roles, origin, headers, source blocking, exception resolution, and escaping. |
| `tests/test_static_accessibility.py` | simple | No-script, reduced-motion, and coarse-pointer safeguards. |
| `tests/test_text_safety.py` | simple | Control-character removal and markup escaping. |

### Local Operations and Infrastructure Planning

| File | Complexity | Purpose |
| --- | --- | --- |
| `Makefile` | moderate | Setup, run, dev, reset, lint, test, build, check, and cleanup workflows. |
| `infra/profiles/aws.json` | simple | Planned-only AWS placement and required future evidence. |
| `infra/profiles/both.json` | simple | Planned-only multi-cloud placement and unresolved risks. |
| `infra/profiles/gcp.json` | simple | Planned-only GCP placement and required future evidence. |
| `infra/README.md` | simple | States that profiles provision no resources and prove no hosted capability. |
| `infra/deployment-profile.schema.json` | simple | Schema for provider, service mapping, eventing, state, and evidence expectations. |
| `scripts/check_docs.py` | moderate | Markdown links, JSON, entry points, and change-brief invariant checks. |
| `scripts/check_generated_freshness.py` | simple | Detects graph drift outside approved generated paths. |
| `scripts/deny_egress_proxy.py` | moderate | Loopback proxy that denies and records outbound browser attempts. |
| `scripts/dev.py` | simple | Starts all backend processes plus Vite and owns coordinated cleanup. |
| `scripts/inspect_state.py` | simple | Read-only view across the four separate SQLite stores. |
| `scripts/launch_platform.py` | complex | Starts, health-checks, omits, or selectively restarts loopback processes. |
| `scripts/reset_demo.py` | simple | Safely removes/recreates only repository-local synthetic state. |
| `scripts/validate_handoff.py` | moderate | Validates handoff provenance, decisions, digests, and sensitive-data exclusions. |

### Project Configuration

| File | Complexity | Purpose |
| --- | --- | --- |
| `.env.example` | simple | Optional data-directory, worker, tracing, API, and web settings. |
| `pyproject.toml` | simple | Python package, dependencies, Ruff, Pytest, and 85% branch-aware coverage gate. |
| `apps/web/package.json` | simple | React/Vite scripts and frontend dependencies. |
| `apps/web/tsconfig.app.json` | simple | Strict browser TypeScript configuration. |
| `apps/web/tsconfig.json` | simple | Root TypeScript project references. |
| `apps/web/tsconfig.node.json` | simple | Vite configuration type-checking. |
| `apps/web/vite.config.ts` | simple | React plugin, loopback proxy, strict port, and jsdom Vitest environment. |

### Architecture and Product Documentation

| File | Complexity | Purpose |
| --- | --- | --- |
| `AGENTS.md` | simple | Canonical repository guidance and truth-preserving architecture constraints. |
| `CLAUDE.md` | simple | Redirects compatible tooling to `AGENTS.md`. |
| `DESIGN.md` | moderate | Custody-docket tokens, layout, accessibility, and component rules. |
| `PRODUCT.md` | moderate | Users, purpose, capabilities, constraints, curriculum, and accessibility. |
| `README.md` | moderate | Main setup, journey, roles, architecture, verification, and limitations. |
| `docs/FIRST_DAYS.md` | moderate | Run, trace, inspect, fail, test, and make a bounded first change. |
| `docs/browser-qa.md` | moderate | Bounded browser, responsive, accessibility, isolation, and recovery evidence. |
| `docs/curriculum-map.md` | simple | Weeks 6–10 baseline, future requests, and required evidence. |
| `docs/design-direction.md` | simple | Trust-first operations-interface direction. |
| `docs/failure-model.md` | moderate | Idempotency, outboxes, delivery, dedupe, replay, dead letter, and legacy rules. |
| `docs/freshness.md` | simple | Commit binding and graph/onboarding drift policy. |
| `docs/insurance-handoff.md` | simple | Synthetic digest-verified handoff and bounded acceptance workflow. |
| `docs/ownership-and-handoff.md` | simple | Team responsibilities, evidence packet, and cross-service completion. |
| `docs/service-catalog.md` | simple | Ports, ownership, stores, contracts, subscriptions, invariants, and teaching debt. |
| `docs/source-alignment.md` | simple | Curriculum/source provenance and production/client claim limits. |
| `docs/adr/ADR-0001-local-service-composition.md` | simple | Original ownership model; process topology superseded by ADR-0004. |
| `docs/adr/ADR-0002-event-fixture.md` | simple | Transactional outbox and deterministic local event-fixture decision. |
| `docs/adr/ADR-0003-demo-authorization.md` | simple | Local header-role decision and production exclusion. |
| `docs/adr/ADR-0004-process-separation.md` | simple | Four-process, four-store, versioned-HTTP topology decision. |
| `docs/adr/ADR-0005-teller-import-compatibility.md` | simple | Immutable rev-1 teller-history decision. |
| `docs/adr/ADR-0006-insurance-evidence-applicability.md` | simple | Payment-owned acceptance of four patterns, one deferral, no runtime compatibility claim. |
| `docs/adr/README.md` | simple | ADR index, supersession, and future decision areas. |
| `docs/architecture/sources/local-data-model.erd.json` | complex | Four-store ERD, same-store constraints, logical identifiers, and outboxes. |
| `docs/architecture/sources/payment-lifecycle.lifecycle.json` | moderate | Business, delivery, outage, exception, and legacy lifecycle states. |
| `docs/architecture/sources/payment-sequence.sequence.json` | moderate | End-to-end workbench-to-reconciliation sequence. |
| `docs/architecture/sources/stalled-payment-diagnosis.workflow.json` | moderate | Evidence-first stalled-payment diagnosis and recovery workflow. |
| `docs/architecture/sources/system-overview.architecture.json` | moderate | Implemented loopback topology, stores, HTTP seams, and no cross-store transactions. |
| `docs/change-requests/CR-006-eventing.md` | simple | Acceptance needs for a real Kafka-backed profile. |
| `docs/change-requests/CR-007-iac.md` | simple | Acceptance needs for plan-only Terraform/Ansible paths. |
| `docs/change-requests/CR-008-observability.md` | simple | Acceptance needs for OpenTelemetry, metrics, SLOs, alerts, and recovery. |
| `docs/change-requests/CR-009-hardening.md` | simple | Acceptance needs for production-shaped identity and security. |
| `docs/change-requests/CR-010-handoff.md` | simple | Reversible production-adapter rollout and operational handoff evidence. |
| `docs/architecture/README.md` | simple | Index of five portable architecture views and their provenance. |
| `docs/architecture/manifest.json` | moderate | Index of generated HTML and delivery/finalize/guarded/browser receipts. |
| `docs/runbooks/payment-stalled.md` | simple | Diagnosis of outages, retries, dead letters, and frozen legacy rows. |
| `docs/runbooks/service-degraded.md` | simple | Trigger/masking/symptom discipline and safe single-process recovery. |

### Archify artifacts outside graph analysis

`docs/architecture/manifest.json` indexes five generated views:

- `system-overview.html`
- `payment-sequence.html`
- `payment-lifecycle.html`
- `local-data-model.html`
- `stalled-payment-diagnosis.html`

For each view, the manifest also records source, delivery, finalize, guarded-context, and browser-check provenance paths. The generated HTML and receipt contents are intentionally not among the 136 graph-analyzed files.

## Complexity Hotspots

The graph marks nine file-level nodes as complex:

| Hotspot | Why to approach carefully |
| --- | --- |
| `apps/web/src/App.tsx` | High coordination load across URL state, roles, polling, errors, bootstrap data, and payment selection. Prefer extracting focused behavior over adding more orchestration inline. |
| `apps/web/src/components/ProofLane.tsx` | Joins multiple independently owned evidence sources and recovery actions. Preserve unavailable-vs-empty distinctions and role bounds. |
| `apps/web/src/styles.css` | Global responsive design system with accessibility and state semantics. Check multiple widths, focus, reduced motion, and status meaning. |
| `src/payments_platform/api.py` | Public compatibility, security, service aggregation, and operational actions meet here. Frozen mappings and failure transparency are easy to break. |
| `src/payments_platform/shared/worker.py` | Central at-least-once processing loop. Changes affect relay ordering, lease behavior, acknowledgements, retries, tests, and all service processes. |
| `src/payments_platform/bus/store.py` | Delivery state machine and replay provenance. Concurrency, lease ownership, retry limits, and aggregate status require focused tests. |
| `src/payments_platform/payments/repository.py` | Owns schema, money reservation, idempotency, legacy seeds, projections, and the payment outbox transaction. Preserve both live and frozen paths. |
| `scripts/launch_platform.py` | Owns process lifecycle, ports, health waits, degraded-mode selection, and cleanup. Avoid terminating listeners the script did not start. |
| `docs/architecture/sources/local-data-model.erd.json` | Encodes physical versus logical relationships across four stores. Do not imply cross-store foreign keys or transactions. |

Moderate-complexity areas that deserve paired reading with tests include `runtime.py`, all three service repositories, `bus/app.py`, `config.py`, `api.ts`, `models.ts`, process-boundary tests, and architecture sequence/lifecycle sources.

## Safe First Contribution

A suitable first change is the bounded `request_channel` exercise from `docs/FIRST_DAYS.md`.

Add a synthetic field with exactly these values:

- `branch`
- `operations-file`
- `customer-portal`

Keep the work within the existing payment path:

1. Add the field to `PaymentCreate` and `PaymentRecord`.
2. Persist it in the payment store; explicitly decide what frozen teller-import rows report without rewriting those rows.
3. Include it in the canonical request hash so the same idempotency key with a changed channel conflicts.
4. Include it in `payment.created.v1` and update the corresponding schema.
5. Display it in the payment docket facts.
6. Add an API/domain test for changed-channel idempotency conflict.
7. Run frozen-contract and legacy-import tests to ensure compatibility still holds.
8. Update the payment sequence source and service catalog if the field changes documented boundaries.
9. Finish with `make check`.

Do **not** use this contribution to introduce Kafka, cloud resources, a fifth service, OpenTelemetry, production identity, real customer channels, cross-store reads, or insurance runtime coupling. The goal is to learn one end-to-end contract change while preserving service ownership, idempotency, compatibility, and evidence boundaries.

## Suggested Working Order

1. Run the platform and verify the four health identities.
2. Follow one normal payment in the Proof Lane.
3. Inspect all four SQLite files with `scripts/inspect_state.py`.
4. Reproduce retry, mismatch, and degraded-ledger paths.
5. Read the matching tests before editing implementation.
6. Make the bounded first contribution.
7. Run focused tests, then `make check`.
8. Update ordinary documentation and architecture source files when behavior changes.
9. Regenerate Understand Anything outputs whenever source-bound graph claims become stale.
