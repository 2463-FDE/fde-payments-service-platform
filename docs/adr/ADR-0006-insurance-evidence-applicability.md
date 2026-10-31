# ADR-0006: Adapt portable insurance evidence without coupling the domains

- Status: accepted
- Date: 2026-10-31

## Context

The synthetic `fde-pc-insurance-modernization` project exported an immutable engineering-evidence manifest for consumer review. The export contains decisions, evaluation limitations and portable patterns, not insurance records. Morrowfield must decide which patterns already have payment-domain evidence without treating the producer's tests or browser matrix as payments acceptance.

The reviewed export is commit `93d0d02183b35dade26b085995588999d73da1c6`, SHA-256 `4635e36e7ee576e592e99cb0f9899f6eb47b5c95cf6da01a943a35980c5c1b4a`. Its contract and all 11 named evidence digests matched while the producer tree was clean at `7dd652726bca4d171fe9a1a514309c8028365f3c`.

## Decision

Adapt four patterns and defer one:

- **Human authority gate — accepted.** ADR-0003 and `tests/test_security_and_exceptions.py` enforce operator-only mutations and reject external origins at the server boundary.
- **Versioned compatibility adapter — accepted with payment terminology.** Frozen public v1 contracts and the rev-1 teller-import repository are pinned by `tests/test_contract_compatibility.py` and `tests/test_legacy_teller_import.py`.
- **Idempotency conflict ledger — accepted with payment terminology.** The payment store persists an idempotency key plus canonical request hash, replays exact requests and rejects changed intent in `tests/test_payment_journey.py`.
- **Transactional outbox with consumer dedupe — accepted.** ADR-0002 and ADR-0004 apply the pattern independently to payment, ledger and reconciliation stores; restart and redelivery evidence lives in `tests/test_service_boundaries.py` and `tests/test_process_separation.py`.
- **Bounded relationship export — deferred.** Source-bound Understand Anything and Archify artifacts support onboarding, but Morrowfield has no runtime graph export boundary and does not need one to complete the current service split.

The producer's deterministic retrieval, model-cost and source browser results remain producer evidence only. No insurance data, graph payload, screenshot or runtime dependency is copied into this repository.

## Consequences

- The handoff applicability step is complete for the current export, but cross-project runtime compatibility remains untested because no integration is intended.
- Future teams may reuse the four accepted patterns only with payment-owned tests and limitations.
- A runtime relationship export requires a new ADR, consumer need and security review; the producer pattern alone is not authority to add it.
- The producer manifest remains unchanged and continues to declare `example-only-not-tested` truthfully.
