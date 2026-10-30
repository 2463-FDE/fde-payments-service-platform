# Ownership and handoff

## Three-person team

| Person | Primary boundary | Secondary duty |
| --- | --- | --- |
| A | Payment initiation and web workbench | API contract and accessibility evidence |
| B | Ledger and event transport | Idempotency and throughput evidence |
| C | Reconciliation and operations | Runbook, exception workflow and rollout evidence |

The integration owner rotates each week. The rotating owner maintains event schemas, the ADR index, cross-service tests and the final evidence manifest. Rotation prevents one person from becoming the only person who can explain the platform.

## Two-person team

| Person | Primary boundary | Shared seam |
| --- | --- | --- |
| A | Payment initiation and web workbench | Event contract and API behavior |
| B | Ledger and reconciliation | Event contract and operational diagnosis |

Both pair on IaC profiles, security boundaries, rollout and the final handoff. One person authors a cross-boundary change; the other reviews and runs its failure evidence.

## Handoff packet

Every service owner hands off:

1. current responsibility and non-responsibility;
2. public API and event contracts;
3. local run and test commands;
4. state store and migration notes;
5. idempotency and failure behavior;
6. observability entry points and one diagnosis path;
7. security boundary and residual risk;
8. open change requests and deferred decisions;
9. evidence paths with hashes where appropriate;
10. rollback or replay cautions.

## Cross-service completion rule

A change is not complete when one service test passes. It is complete when:

- the producing service, event contract and consuming service agree;
- duplicate and failure behavior are exercised;
- operator-visible state remains coherent;
- documentation and diagrams match the source;
- the other owner can reproduce the evidence from a clean local reset.

## Current compatibility prerequisite

The independently built solo repository has not been inspected or modified by this project. A genuine compatibility check remains pending until it provides a synthetic manifest matching `handoff/insurance-evidence.schema.json`. The team must validate the manifest, confirm that referenced evidence exists and matches its digest in the solo repository, then record which decisions or patterns are accepted, adapted, or rejected here.
