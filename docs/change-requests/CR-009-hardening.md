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

## Intake pipeline threats

Extend the threat model to uploaded documents and model output: prompt injection inside a document (see the note fixture in [`fixtures/intake-documents/`](../../fixtures/intake-documents/manifest.json)), one customer's documents leaking to another, agents or tools holding more permission than they need, and unsafe handling of model output. Each gets a red-team case.
