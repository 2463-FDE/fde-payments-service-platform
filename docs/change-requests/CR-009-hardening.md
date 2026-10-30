# CR-009: Production-shaped trust boundary

Source asset: [`fixtures/change-briefs/week-09-hardening.json`](../../fixtures/change-briefs/week-09-hardening.json).

## Learner objective

Threat-model the payment path and add a hardened profile that replaces user-selected headers with short-lived, audience-bound identity while keeping the local demo profile isolated.

## Required decisions

- user and service identity separation;
- role and resource authorization;
- replay and exception-resolution permissions;
- data minimization and masking;
- secret storage and CI scanning;
- cross-cloud identity for the Both profile;
- audit and red-team scope.

## Minimum evidence

A threat model, hardened authentication and authorization tests, adversarial cases for replay, idempotency, role confusion and output handling, scanning results, governance mapping and residual risk. A signed token alone is not a complete hardening result.
