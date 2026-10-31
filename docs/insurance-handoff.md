# Solo insurance evidence handoff

The source project is `fde-pc-insurance-modernization`. This repository inherits engineering discipline, not insurance data or an unrelated narrative reset.

## Contract

The solo project may provide one JSON manifest matching [`handoff/insurance-evidence.schema.json`](../handoff/insurance-evidence.schema.json). It contains:

- ADR identifiers, statuses and short summaries;
- evaluation baseline names, synthetic fixture paths, results and limitations;
- portable graph patterns, with insurance-specific fields explicitly excluded;
- evidence file paths and SHA-256 digests.

It must declare `syntheticOnly: true`.

## Local validation

The example proves the shape only:

```bash
.venv/bin/python scripts/validate_handoff.py handoff/example-insurance-evidence.json
```

The example has `compatibilityStatus: example-only-not-tested` and no evidence files. It does not claim that the two repositories have been tested together.

## Team acceptance workflow

1. Receive the manifest without copying data into this repository.
2. Validate the contract structure.
3. In the solo repository, verify each referenced evidence file and digest.
4. Review each decision and graph pattern for payment-domain applicability.
5. Write a local ADR that marks it accepted, adapted, deferred, or rejected.
6. Add only the resulting decision summary to this repository.
7. Record the final manifest digest and compatibility date.

## Prohibited transfer

Do not transfer policy identifiers, claim records, people, addresses, documents, prompts containing customer content, vector data, graph data, screenshots, messages, learner submissions, or private evaluation reports.

## Recorded depth export

On 2026-10-31, the consumer checked the exact committed depth export in the clean producer worktree without copying it into this repository:

- producer export commit: `93d0d02183b35dade26b085995588999d73da1c6`;
- producer HEAD observed at check time: `7dd652726bca4d171fe9a1a514309c8028365f3c`;
- export path: `handoff/payments-insurance-evidence.json`;
- export SHA-256: `4635e36e7ee576e592e99cb0f9899f6eb47b5c95cf6da01a943a35980c5c1b4a`;
- consumer schema: `handoff/insurance-evidence.schema.json`, contract version `1.0`, SHA-256 `61271cc5bf6dfb60c02c581621136cda5ba546b6743694375e8aa7a1438015a8`;
- strict contract shape and local validator: passed;
- named committed evidence digests: 11 of 11 matched.

This accepts the bytes as a conforming synthetic contract, not as cross-project runtime compatibility. The producer correctly keeps `compatibilityStatus: example-only-not-tested`.

## Consumer disposition

[ADR-0006](adr/ADR-0006-insurance-evidence-applicability.md) records the payment-domain review: human authority, versioned compatibility, idempotency conflict handling and transactional outbox/dedupe are accepted with payment-owned evidence; a runtime relationship export is deferred. The relevant payments checks passed in `make check`.

No runtime coupling, learner or cohort pilot, producer browser-evidence inheritance, or broader compatibility claim follows from this review. Any future export must be revalidated by digest and applicability rather than treated as transitively accepted.
