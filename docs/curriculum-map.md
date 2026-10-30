# Weeks 6-10 curriculum map

The implemented baseline gives teams a believable brownfield and leaves the curriculum work unsolved.

| Week | Implemented baseline | Team change request | Evidence that must be new |
| --- | --- | --- | --- |
| 6 | Outbox, event contract, attempts, retry, replay, consumer idempotency, trace field | [CR-006](change-requests/CR-006-eventing.md) | Real broker profile, delivery semantics, redelivery, lag or throughput, failure runbook |
| 7 | Service boundaries and planned AWS/GCP/Both placement JSON | [CR-007](change-requests/CR-007-iac.md) | Terraform validation and plan summaries, Ansible check mode, state, secrets and teardown decisions |
| 8 | Trace ID propagation, structured request and event logs, controlled failure | [CR-008](change-requests/CR-008-observability.md) | OTel spans/metrics/logs, SLO, alert, failure diagnosis and recovery evidence |
| 9 | Local role authorization, local-origin boundary, CSP, JSON output, escaped display fields | [CR-009](change-requests/CR-009-hardening.md) | Threat model, hardened identity profile, least privilege, adversarial tests, residual risk |
| 10 | ADRs, runbook, ownership model, deterministic regression suite, handoff manifest shape | [CR-010](change-requests/CR-010-handoff.md) | Rollout and rollback plan, system-wide verification, consolidated decision index and operational handoff |

## Phase inheritance from Weeks 1-5

The solo insurance project is expected to export only portable engineering evidence:

- accepted, deferred and superseded ADR summaries;
- evaluation baseline names, fixtures, results and limitations;
- graph patterns that connect decisions, evidence and service scope;
- file identities and SHA-256 digests for the exported evidence.

The contract is [documented here](insurance-handoff.md). No policy, claim, person, address, document corpus, prompt, or learner submission crosses into this repository.

## Assessment-safe posture

The change briefs provide ambiguity, constraints, simulated pushback, delayed reply metadata, coaching prompts and acceptance evidence. They contain no grades, answer keys, private instructor notes, or real messages.
