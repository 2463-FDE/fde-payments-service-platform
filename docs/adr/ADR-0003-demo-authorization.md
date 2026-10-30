# ADR-0003: Keep demo authority obvious and server-enforced

- Status: accepted
- Date: 2026-10-30

## Context

The local workbench needs useful permission states without a real identity provider, secret or external login.

## Decision

Use the explicit `X-Demo-Role` header with three narrow roles. Every API action validates the role. The UI role switch is only a convenience and never grants authority by itself.

## Consequences

- Permission and forbidden states work offline.
- The design is intentionally unsuitable for production because headers are unsigned and user-selected.
- The API also rejects non-local browser origins and emits a same-origin CSP.
- CR-009 owns the production-shaped identity and threat-model work.
