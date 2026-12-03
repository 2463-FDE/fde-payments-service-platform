# Project agent memory

This file is the project's committed home for project-intrinsic agent knowledge: build, test, release, architecture, and sharp-edge notes that should travel with the code.

- Run `make setup`, then `make check`; the production-style local app is `make run` on `127.0.0.1:8461`.
- The product is synthetic-only. Never describe the SQLite event fixture as Kafka, local trace logs as OpenTelemetry, or planned profiles under `infra/` as provisioned cloud resources.
- Service ownership is payment, ledger, reconciliation, and event fixture. Each domain store has its own SQLite file and transactional outbox; see `docs/service-catalog.md` and `docs/failure-model.md`.
- Payment creation requires `Idempotency-Key`. Replay additionally requires operator role and `X-Confirm-Replay: replay-local-event`.
- `scripts/reset_demo.py` removes only the configured local data directory. Do not edit `.local` databases as a recovery technique.
- Week 6-10 agent work calls models only through the FDE program gateway with `FDE_GATEWAY_KEY` from the environment (`docs/model-access.md`); tests stay offline. Intake documents under `fixtures/intake-documents/` are synthetic; regenerate them with `scripts/generate_intake_documents.py`, never add real ones.
- Keep the Week 6-10 briefs under `fixtures/change-briefs/` unsolved. Their target implementations require new execution evidence.
- Architecture HTML is portable output; candidate JSON, source ranges and receipts live under `docs/architecture/` for regeneration.
- The Understand Anything graph is source-bound to its recorded commit. After source changes, regenerate it with `UNDERSTAND_NO_WORKTREE_REDIRECT=1` and update the graph-derived onboarding guide.

## Maintaining this file

Keep this file for knowledge useful to almost every future agent session in this project.
Do not repeat what the codebase already shows; point to the authoritative file or command instead.
Prefer rewriting or pruning existing entries over appending new ones.
When updating this file, preserve this bar for all agents and keep entries concise.
