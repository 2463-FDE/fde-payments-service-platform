# Project agent memory

This file is the project's committed home for project-intrinsic agent knowledge: build, test, release, architecture, and sharp-edge notes that should travel with the code.

- Run `make setup`, then `make check`; the production-style local app is `make run` on `127.0.0.1:8461`.
- The product is synthetic-only. Never describe the SQLite event fixture as Kafka, local trace logs as OpenTelemetry, or planned profiles under `infra/` as provisioned cloud resources.
- Service ownership is payment, ledger, reconciliation, and event fixture. Each domain store has its own SQLite file and transactional outbox; see `docs/service-catalog.md` and `docs/failure-model.md`.
- Payment creation requires `Idempotency-Key`. Replay additionally requires operator role and `X-Confirm-Replay: replay-local-event`.
- `scripts/reset_demo.py` removes only the configured local data directory. Do not edit `.local` databases as a recovery technique.
- Keep the Week 6-10 briefs under `fixtures/change-briefs/` unsolved. Their target implementations require new execution evidence.
- Architecture HTML is portable output; candidate JSON, source ranges and receipts live under `docs/architecture/` for regeneration.
- The Understand Anything graph is source-bound to its recorded commit. After source changes, regenerate it with `UNDERSTAND_NO_WORKTREE_REDIRECT=1` and update the graph-derived onboarding guide.

## Review guidelines

For Codex (and any reviewer) on learner pull requests. Learners fork this repo for the FDE program; the PR to their fork's `main` is their team's end-of-week delivery and is treated as a production push.

- **Context:** Morrowfield Payment Control is a synthetic regional bank's payment platform (payment gateway, ledger, reconciliation, event-bus fixture). Teams of two or three work in Weeks 6-10. The client's asks are `docs/change-requests/CR-006` to `CR-010`, with source briefs in `fixtures/change-briefs/`.
- **Review against the ask:** find the change request this PR targets (the PR or its review request names it; otherwise infer from the week). Judge whether the PR delivers that request and nothing it does not ask for.
- **Major (must fix before merging to `main`):** the PR misses or breaks the targeted request; it changes the frozen public v1 API or drops the 1996 teller-import history; it breaks idempotency, exactly-once journal posting or balanced lines; a service reaches into another's store instead of its versioned HTTP contract; docs or code claim Kafka, PostgreSQL, OpenTelemetry or cloud resources without real execution evidence; real data or credentials are added; `make check` fails or `make run` no longer starts.
- **Minor:** missing failure-drill or redelivery evidence, unclear naming, runbooks or the service catalog not updated, weak test coverage for new paths.
- **Scope creep:** flag work beyond the targeted request (later weeks' topics, new services, new frameworks, speculative features) as a finding to remove or defer. Do not suggest new features, rewrites or extra infrastructure. Prefer the smallest change that meets the ask.
- **Output:** list major findings first, then minor, then scope creep; each with file and line and the concrete change to make. End with one line: `Delivery: ready` or `Delivery: fix first`.

## Maintaining this file

Keep this file for knowledge useful to almost every future agent session in this project.
Do not repeat what the codebase already shows; point to the authoritative file or command instead.
Prefer rewriting or pruning existing entries over appending new ones.
When updating this file, preserve this bar for all agents and keep entries concise.
