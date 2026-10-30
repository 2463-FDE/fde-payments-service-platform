# Morrowfield Payment Control onboarding

> Generated from `.ua/knowledge-graph.json`, analyzed at commit `bbb832f281c1821eabf29befdfccbfc55ecb2ecf` on 2026-10-30. The graph covers 151 files, 248 nodes, 436 relationships, 10 architecture layers, and a 13-step guided tour.

## Project overview

Morrowfield Payment Control is a synthetic, local-first regional-bank payment brownfield. It lets a small team initiate an ACH-style payment, inspect event delivery, verify a balanced journal, compare synthetic clearing evidence, recover a controlled timeout, resolve a controlled mismatch, and work through unsolved Weeks 6–10 change requests.

The implementation is a modular monolith rather than a distributed deployment. Payment initiation, ledger posting, reconciliation, and event delivery have explicit ownership and separate SQLite stores, but run in one local FastAPI process. The React workbench presents the operator evidence needed to follow a payment across those boundaries.

### Primary technology

- **Backend:** Python, FastAPI, Pydantic, Uvicorn, SQLite
- **Frontend:** TypeScript, React, Vite
- **Verification:** Pytest, coverage, Vitest, Testing Library, Ruff, TypeScript
- **Contracts and learning data:** JSON Schema and deterministic JSON fixtures
- **Documentation and views:** Markdown plus validated standalone Archify HTML
- **Build and local operation:** Make and Python scripts

### Claim boundaries

Keep these distinctions visible while working in the repository:

- The event transport is a deterministic SQLite fixture, **not Kafka**.
- The service stores are SQLite, **not PostgreSQL**.
- Structured local logs are useful evidence, **not a hosted OpenTelemetry backend**.
- `X-Demo-Role` is an enforced teaching scaffold, **not production authentication**.
- The AWS, GCP, and combined profiles are planning records, **not provisioned infrastructure**.
- The insurance export and six named digests are technically accepted, while broader payment-domain adoption remains **untested**.
- Automated Archify browser checks are **not perceptual visual review**; only the guarded reruns carry separate pre-navigation ownership and denial receipts.
- Every bank, person, account, payment, clearing record, and scenario is fictional.

## Architecture layers

| Layer | Responsibility | Key entry points |
| --- | --- | --- |
| UI Workbench | React operations interface, browser API client, evidence presentation, and static assets | `apps/web/src/App.tsx`, `apps/web/src/api.ts`, `apps/web/src/components/PaymentForm.tsx`, `apps/web/src/components/ProofLane.tsx` |
| API & Composition | FastAPI surface, local boundary, role checks, settings, tracing, and runtime wiring | `src/payments_platform/api.py`, `src/payments_platform/runtime.py`, `src/payments_platform/security.py` |
| Payment Domain | Payment validation, account reservation, idempotency, persistence, and state projection | `src/payments_platform/payments/models.py`, `service.py`, `repository.py` |
| Event Platform | Transactional outboxes, local event storage, relay, pump, retry, dead letter, and replay | `src/payments_platform/events/store.py`, `relay.py`, `pump.py`, `src/payments_platform/shared/db.py` |
| Accounting & Reconciliation | Balanced journals, clearing comparison, exception state, and safe resolution output | `src/payments_platform/ledger/`, `src/payments_platform/reconciliation/`, `src/payments_platform/shared/text.py` |
| Verification & Automation | API and UI tests plus local setup, reset, inspection, QA isolation, and validation scripts | `tests/`, `apps/web/src/App.test.tsx`, `scripts/`, `Makefile` |
| Contracts & Learning Data | Request/event schemas, fictional learner briefs, and synthetic handoff evidence | `contracts/`, `fixtures/change-briefs/`, `handoff/` |
| Architecture Evidence | Validated Archify sources, standalone views, manifests, receipts, and browser evidence | `docs/architecture/` |
| Learning Documentation | Product, onboarding, failure, ownership, curriculum, ADR, runbook, design, and QA guidance | `README.md`, `PRODUCT.md`, `docs/FIRST_DAYS.md`, `docs/service-catalog.md` |
| Project Support & Planned Infrastructure | Manifests, compiler settings, local environment examples, design metadata, and planned cloud profiles | `pyproject.toml`, `apps/web/package.json`, `.env.example`, `infra/` |

## Key concepts

### Bounded ownership in one process

`PlatformRuntime.create` in `src/payments_platform/runtime.py` is the composition root. It initializes separate payment, ledger, reconciliation, and event stores, then wires services through versioned events. This preserves ownership seams without requiring a broker, container stack, or cloud account for the baseline.

### Idempotent payment initiation

The payment service normalizes untrusted fields and hashes a canonical request. The payment repository owns the idempotency key and account reservation transaction:

- same key + same request returns the original payment;
- same key + changed request produces a conflict;
- an account reservation, payment row, and `payment.created.v1` outbox row commit together.

### Transactional outbox and deterministic delivery

Each bounded store writes its domain state and outgoing event in one SQLite transaction. `OutboxRelay` moves undispatched rows to `EventStore`; `EventPump` invokes topic handlers and records attempts. `PlatformCycle` repeats relay and pump rounds until no work remains or its round limit is reached.

The fixture makes retry, dead-letter, deduplication, and replay behavior inspectable. It deliberately does not claim broker partitions, consumer groups, schema registry behavior, or Kafka failure evidence.

### Exactly-once journal effect

Ledger persistence uses payment identity as the duplicate boundary. Replaying a source event may add transport evidence, but it must not create a second journal. A valid journal contains balanced debit and credit lines and emits `ledger.posted.v1` transactionally.

### Reconciliation as evidence comparison

Reconciliation compares the posted journal amount with deterministic clearing evidence. Equal amounts settle the payment. The mismatch scenario opens an exception with expected, clearing, and difference values; only the reconciliation analyst role can resolve it.

### Explicit failure states

The event fixture records `pending`, `retry`, `processed`, and `dead_letter` outcomes. The controlled ledger timeout fails once and requires another cycle. The frontend intentionally stops automatic polling while an event waits in retry or dead letter so recovery remains an operator-visible action.

### Local authorization and text safety

The server—not only the interface—checks the demo role. Operators initiate, retry, and replay; reconciliation analysts resolve exceptions; auditors read evidence. Untrusted notes and payment text are normalized, and display output is escaped before it returns to the browser.

### Unsolved learner work

The Week 6–10 fixtures supply ambiguity, constraints, ownership seams, coaching prompts, and required evidence. They do not implement Kafka, infrastructure as code, hosted observability, hardened identity, or final rollout work for the learner.

### Bounded browser and handoff evidence

The browser QA record separates prior desktop/mobile flow evidence from the completed 320px, 768px, native 200% zoom, keyboard-focus, reduced-motion, no-script, controlled-error, and auditor-permission checks. It also marks the original Archify browser contexts unverified for pre-navigation ownership and denial enforcement, then points to fresh guarded reruns for all five unchanged HTML artifacts.

The insurance handoff record similarly separates byte-level technical acceptance from broader adoption: the exact committed producer export passed schema validation and all six named evidence digests matched, but `compatibilityStatus: example-only-not-tested` remains authoritative for payment-domain applicability.

### Commit-bound generated artifacts

The Understand Anything graph records the clean implementation commit. A later commit may add only `.ua/` and this onboarding guide without making the graph stale. Any other source or ordinary documentation change requires graph regeneration.

## Guided tour

### 1. Project boundaries

Read `README.md` and `PRODUCT.md`. Establish the fictional product journey, local-only constraints, roles, evidence goals, and limitations before interpreting implementation choices.

### 2. First-days map

Read `docs/FIRST_DAYS.md`, `docs/service-catalog.md`, and `docs/ownership-and-handoff.md`. These documents explain the recommended exploration sequence, who owns each state transition, and where the technically accepted but adoption-untested insurance handoff is recorded.

### 3. Runtime composition

Open `src/payments_platform/api.py`, then `runtime.py`, `config.py`, and `security.py`. Follow application creation into repository initialization, service wiring, middleware, role-gated endpoints, and static frontend serving.

### 4. Payment ownership

Read `payments/models.py`, `payments/service.py`, and `payments/repository.py` alongside `contracts/payment-create.schema.json`. Trace validation, normalization, request hashing, idempotency lookup, account reservation, and the first transactional outbox write.

### 5. Event delivery loop

Continue through `shared/db.py`, `events/relay.py`, `events/store.py`, and `events/pump.py`. Follow one outbox row as it becomes a stored event, starts an attempt, reaches a handler, and becomes processed, retryable, or dead-lettered.

### 6. Balanced ledger

Read `ledger/service.py`, `ledger/repository.py`, and `ledger/models.py`. Pay attention to the one-time timeout simulation, payment-level uniqueness, balanced lines, and `ledger.posted.v1` publication.

### 7. Clearing comparison

Read `reconciliation/service.py`, `repository.py`, and `models.py`, then inspect `shared/text.py`. Compare the matched and mismatch paths and note where role enforcement and output escaping happen.

### 8. Workbench orchestration

Start with `apps/web/index.html`, then move to `main.tsx`, `App.tsx`, `api.ts`, and `models.ts`. The shell supplies the bounded no-script fallback; the React path coordinates selected-payment state, URL state, roles, bootstrap data, and bounded polling.

### 9. Evidence and exceptions

Read `PaymentForm.tsx`, `ProofLane.tsx`, `RecentPayments.tsx`, `ExceptionQueue.tsx`, and `StateMark.tsx`. These components turn the backend ownership and failure model into operator-visible controls and evidence.

### 10. Behavioral proof

Use `tests/test_payment_journey.py`, `test_security_and_exceptions.py`, `test_event_store.py`, `test_text_safety.py`, `test_static_accessibility.py`, and `apps/web/src/App.test.tsx` as executable specifications. They cover the standard journey, replay safety, retries, roles, origin denial, mismatch resolution, escaping, frontend state preservation, no-script guidance, reduced motion, and coarse-pointer controls.

### 11. Learner change desk

Read `docs/curriculum-map.md`, `src/payments_platform/change_briefs.py`, and the fixtures under `fixtures/change-briefs/`. Then inspect `ChangeBriefs.tsx` to see how unsolved work is presented without pre-implementing it.

### 12. Architecture and diagnosis

Open `docs/architecture/README.md`, `manifest.json`, and the source JSON under `docs/architecture/sources/`. The guarded-review directories retain fresh automated browser receipts plus process-specific pre-navigation denial and Chrome ownership evidence. Pair the stalled-payment view with `docs/runbooks/payment-stalled.md`; automated checks still do not claim perceptual review.

### 13. Handoff and freshness

Finish with `docs/insurance-handoff.md`, `handoff/insurance-evidence.schema.json`, `scripts/validate_handoff.py`, `docs/freshness.md`, and `scripts/check_generated_freshness.py`. The first set records exact technical acceptance without claiming broader adoption; the second keeps graph evidence bound to the clean implementation commit.

## File map

### UI Workbench

- `apps/web/index.html` — document shell, React mount point, and bounded no-JavaScript local identity fallback.
- `apps/web/src/App.tsx` — root workbench state, URL-backed views, selected-payment custody, roles, loading, and polling.
- `apps/web/src/api.ts` — typed same-origin API calls and `ApiError` handling.
- `apps/web/src/models.ts` — shared frontend data contracts.
- `apps/web/src/components/PaymentForm.tsx` — operator initiation and idempotency controls.
- `apps/web/src/components/ProofLane.tsx` — event, journal, reconciliation, retry, and replay evidence.
- `apps/web/src/components/ExceptionQueue.tsx` — open mismatches and analyst-only resolution.
- `apps/web/src/styles.css` — responsive custody-docket visual system and semantic states.

### API & Composition

- `src/payments_platform/api.py` — application factory, middleware, routes, response projections, and static mount.
- `src/payments_platform/runtime.py` — repositories, services, handlers, relay, pump, and cycle wiring.
- `src/payments_platform/config.py` — environment-derived local settings and database paths.
- `src/payments_platform/security.py` — role parsing, authorization, and local-origin checks.
- `src/payments_platform/observability.py` — trace context, structured local logs, and timing.
- `src/payments_platform/change_briefs.py` — deterministic fixture catalog.

### Payment Domain

- `src/payments_platform/payments/models.py` — payment command, states, simulations, accounts, and records.
- `src/payments_platform/payments/service.py` — normalization, canonical hashing, idempotency semantics, and state projection.
- `src/payments_platform/payments/repository.py` — schema, account seed data, reservation, persistence, and payment outbox.

### Event Platform

- `src/payments_platform/shared/db.py` — transaction context and reusable outbox functions.
- `src/payments_platform/shared/clock.py` — canonical UTC timestamps.
- `src/payments_platform/events/store.py` — events, attempts, statuses, replay cloning, and statistics.
- `src/payments_platform/events/relay.py` — service outbox relay.
- `src/payments_platform/events/pump.py` — handler dispatch and multi-round cycle execution.
- `src/payments_platform/events/models.py` — stored-event and cycle result records.

### Accounting & Reconciliation

- `src/payments_platform/ledger/models.py` — journal and line records with debit/credit totals.
- `src/payments_platform/ledger/service.py` — payment-created handler and timeout simulation.
- `src/payments_platform/ledger/repository.py` — unique balanced posting and ledger outbox.
- `src/payments_platform/reconciliation/models.py` — comparison and resolution evidence.
- `src/payments_platform/reconciliation/service.py` — ledger-posted handler and resolution delegation.
- `src/payments_platform/reconciliation/repository.py` — deterministic clearing comparison, exception lifecycle, and outcome outbox.
- `src/payments_platform/shared/text.py` — control-character removal and HTML escaping.

### Verification & Automation

- `tests/conftest.py` — isolated API client and standard fixtures.
- `tests/test_payment_journey.py` — settlement, idempotency, retry, and replay behavior.
- `tests/test_security_and_exceptions.py` — roles, origin checks, blocked accounts, mismatches, and escaped output.
- `tests/test_event_store.py` — event identity deduplication.
- `tests/test_static_accessibility.py` — no-script, reduced-motion, and coarse-pointer safeguards.
- `apps/web/src/App.test.tsx` — bootstrap and frontend state transitions.
- `scripts/dev.py` — task-owned API and Vite process lifecycle.
- `scripts/reset_demo.py` — safety-checked synthetic state reset.
- `scripts/check_docs.py` — links, JSON, and fixture invariants.
- `Makefile` — setup, run, lint, test, build, and complete checks.

### Contracts & Learning Data

- `contracts/payment-create.schema.json` — payment request contract.
- `contracts/events/*.schema.json` — versioned domain event contracts.
- `fixtures/change-briefs/*.json` — unsolved Weeks 6–10 requests.
- `handoff/insurance-evidence.schema.json` — synthetic handoff contract.
- `handoff/example-insurance-evidence.json` — bounded example payload.

### Architecture Evidence

- `docs/architecture/manifest.json` — analyzed revision and artifact provenance.
- `docs/architecture/sources/*.json` — typed source models for the five views.
- `docs/architecture/*.html` — standalone interactive renderings.
- `docs/architecture/*.delivery.json` — delivery receipts.
- `docs/architecture/evidence/` — strict finalize and browser-check evidence; each `guarded-review-1/` directory pairs an automated browser receipt with retained pre-navigation ownership and denial evidence.

### Learning Documentation

- `README.md` — project entry point and runnable journey.
- `PRODUCT.md` — product intent and success conditions.
- `docs/FIRST_DAYS.md` — onboarding sequence.
- `docs/service-catalog.md` — ownership and service boundaries.
- `docs/failure-model.md` — idempotency, retries, dead letters, and replay.
- `docs/curriculum-map.md` — Weeks 6–10 mapping.
- `docs/adr/` — local composition, event fixture, and demo authorization decisions.
- `docs/runbooks/payment-stalled.md` — evidence-first recovery procedure.

### Project Support & Planned Infrastructure

- `pyproject.toml` — Python package, dependencies, Ruff, Pytest, and coverage.
- `apps/web/package.json` — React/Vite/Vitest dependencies and scripts.
- `apps/web/tsconfig*.json` — TypeScript project configuration.
- `.env.example` — local runtime settings without credentials.
- `.impeccable/design.json` — extracted design-system metadata.
- `infra/deployment-profile.schema.json` and `infra/profiles/` — planned-only deployment choices.

## Complexity hotspots

### Authored runtime hotspots

- **`src/payments_platform/api.py` — complex.** It combines middleware, authorization dependencies, response projections, all HTTP endpoints, background processing, replay, metrics, and static serving. Start at `create_app`, then read each nested route as a thin adapter over `PlatformRuntime`.
- **`src/payments_platform/payments/repository.py` — complex.** It owns the most sensitive transaction: idempotency lookup, account validation, balance reservation, payment creation, and outbox insertion. Preserve the transaction boundary when changing it.
- **`src/payments_platform/events/store.py` — moderate but central.** Status transitions, attempts, replay identity, and dead-letter behavior meet here. Changes can affect every failure scenario.
- **`src/payments_platform/reconciliation/repository.py` — moderate but stateful.** It controls match/exception creation, resolution constraints, and outcome publication.
- **`src/payments_platform/ledger/repository.py` — moderate and invariant-heavy.** Payment uniqueness and debit/credit balance protect replay safety.

### Frontend hotspots

- **`apps/web/src/App.tsx` — moderate.** It coordinates most browser state and asynchronous refresh behavior. Verify selected-payment preservation and polling rules after changes.
- **`apps/web/src/components/PaymentForm.tsx` — moderate.** It carries many controlled fields, role state, simulations, idempotency, and submission feedback.
- **`apps/web/src/components/ProofLane.tsx` — moderate.** It joins transport, journal, and reconciliation evidence with retry/replay actions.
- **`apps/web/src/styles.css` — complex.** It contains the complete responsive visual system. Test desktop and narrow mobile layouts when changing shared selectors or tokens.

### Generated and evidence-heavy files

The standalone Archify HTML files and detailed finalize/browser evidence are large because they embed validated views and export support. Treat them as generated artifacts: change the corresponding source under `docs/architecture/sources/`, rerun the Archify finalize pipeline, and commit the refreshed receipt and evidence rather than hand-editing the HTML.

## Safe first contribution

1. Run the existing verification suite with `make check`.
2. Exercise the standard payment, one-time timeout, mismatch, replay, and analyst-resolution paths.
3. Choose one bounded owner and identify its request/event contracts before editing.
4. Add or adjust tests at the same boundary as the change.
5. Keep synthetic and production claims explicit in code, fixtures, and documentation.
6. If source or ordinary documentation changes, regenerate Understand Anything and this guide before handoff.
