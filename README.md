# Morrowfield Payment Control

A fresh, fictional regional-bank payment operations brownfield for teams of two or three in Weeks 6-10 of the accepted LTIM FDE v3 curriculum.

> **Synthetic only.** Morrowfield Regional Bank, every person, account, payment, clearing record, message, and scenario in this repository is fictional. This repository has no production connection and does not represent an LTM client engagement.

## What works now

A learner can initiate an ACH-style payment, reuse or conflict an idempotency key, inspect the local event chain, verify a balanced journal, reconcile a synthetic clearing record, retry a controlled ledger timeout, open a controlled amount mismatch, resolve the exception with a bounded local role, kill one service and watch the platform degrade honestly, restart it and watch the backlog catch up, and read the frozen 1996 teller-import history that every change must keep carrying.

The platform is four independently runnable loopback processes:

- the **payment gateway** (8461) owns accounts, reservations, idempotency, payment state projection, the teller-import history and the frozen public v1 API that the legacy branch terminal still reads;
- the **ledger service** (8463) owns exactly-once journal posting per payment and balanced lines;
- the **reconciliation service** (8464) owns the synthetic clearing comparison and exception resolution;
- the **event-bus fixture** (8465) owns event identity, per-consumer deliveries, leases, redelivery, dead letters and replay audit.

Each service has its own SQLite store and transactional outbox and reaches its siblings only over versioned local HTTP contracts. `make run` starts all four through a small launcher that can also skip (`--without`) or restart (`--only`) one service for failure drills.

The bus fixture is **not Kafka**. SQLite is **not PostgreSQL**. The local logs are **not an OpenTelemetry backend**. The shared internal token is **not service identity**. Later curriculum work must produce real evidence before making those claims.

## First run

Requirements: Python 3.11 or newer, Node.js, npm, and Make. No Docker, cloud account, or authoring tool is required. A personal FDE gateway key is needed only for the Week 6-10 agent work.

```bash
make setup
make run
```

Open <http://127.0.0.1:8461>. The production-style local command builds the TypeScript interface, serves it from the gateway, and runs the ledger, reconciliation and event-bus processes beside it.

For a separate Vite dev server on top of the full platform:

```bash
make dev
```

Open <http://127.0.0.1:8462>. The scripts refuse occupied ports and stop only the processes they start.

Reset only this repository's synthetic state:

```bash
make reset
```

## Try the business journey

1. Keep the **Operator** role and initiate the default payment.
2. Open **Proof lane** to follow `payment.created.v1`, `ledger.posted.v1`, and `reconciliation.matched.v1`.
3. Replay the source event. The event count grows, but the journal count stays one.
4. Create a payment with **Ledger times out once**, then advance the eligible retry.
5. Create a payment with **Clearing amount mismatch**.
6. Change to **Reconciliation analyst** and resolve the exception with a synthetic note.
7. Open **Change desk** for the unsolved Week 6-10 requests.

## Roles

| Local role | Read payment evidence | Initiate / retry / replay | Resolve reconciliation |
| --- | --- | --- | --- |
| Operator | Yes | Yes | No |
| Reconciliation analyst | Yes | No | Yes |
| Auditor | Yes | No | No |

The `X-Demo-Role` header is obvious local teaching scaffolding. It is authorized server-side, but it is not production authentication. Replacing it belongs to [CR-009](docs/change-requests/CR-009-hardening.md).

## Verification

```bash
make check
```

This runs Python lint, TypeScript checks, API and domain tests with an 85% coverage gate, frontend interaction tests, the production build, documentation link checks, and fixture checks.

Useful focused commands:

```bash
make test-python
make test-web
PAYMENTS_DATA_DIR=.local .venv/bin/python scripts/inspect_state.py
.venv/bin/python scripts/validate_handoff.py handoff/example-insurance-evidence.json
```

## Learn the repository

Start with [First days](docs/FIRST_DAYS.md), then use these portable maps:

- [Architecture overview](docs/architecture/README.md)
- [Service catalog](docs/service-catalog.md)
- [Failure and idempotency model](docs/failure-model.md)
- [Request and event contracts](contracts/README.md)
- [Curriculum and change-request map](docs/curriculum-map.md)
- [Ownership and handoff](docs/ownership-and-handoff.md)
- [Solo insurance evidence contract](docs/insurance-handoff.md)
- [Source alignment](docs/source-alignment.md)
- [Design system](DESIGN.md) and [browser QA](docs/browser-qa.md)

The committed Understand Anything graph and onboarding guide are generated after the implementation commit. See `.ua/knowledge-graph.json` and `docs/generated/UA_ONBOARDING.md` when present.

## Implemented, simulated, learner work, future integration

| Classification | Included |
| --- | --- |
| Implemented baseline | FastAPI endpoints, service-owned SQLite stores, transactional outboxes, deterministic relay and event pump, balanced ledger, clearing match/exception, role checks, React workbench, tests |
| Deterministic simulation | Synthetic accounts and clearing records, one-time ledger timeout, amount mismatch, delayed stakeholder reply metadata |
| Unsolved learner work | Kafka transport and lag evidence, Terraform/Ansible/CI paths, OpenTelemetry/SRE evidence, hardened identity and threat model, rollout and final handoff |
| Optional future integration | AWS, GCP, Both, managed Kafka, hosted telemetry, real identity providers, production clearing adapters |

## Genuine limitations

- No Kafka broker, consumer group, schema registry, or broker failure has run.
- No cloud resource or Terraform plan has been created by this starter.
- No OpenTelemetry collector or hosted observability backend is configured.
- No real identity provider, email provider, Neo4j instance, or production data source is used. From Week 6, learner-built agents call Claude Haiku only through the FDE program gateway ([model access](docs/model-access.md)).
- Compatibility with the separately built `fde-pc-insurance-modernization` repository is not yet tested. The prerequisite is a synthetic manifest that passes `handoff/insurance-evidence.schema.json` and the validation described in [the handoff guide](docs/insurance-handoff.md).
