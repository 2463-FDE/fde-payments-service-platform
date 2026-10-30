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

## Recorded contract milestone

On 2026-10-30, the consumer checked the exact committed producer export without copying it into this repository:

- producer export commit: `c6073716343f22274917c8fce407c181db405717`;
- producer HEAD observed at check time: `ce76b17c40a64a222c3f59d912baa9186adbca2a`;
- export path: `handoff/payments-insurance-evidence.json`;
- export SHA-256: `13bcbb84bad51be2f2b5cbd21b99c8af37432b14498df81134595f2a06de1ded`;
- consumer schema: `handoff/insurance-evidence.schema.json`, contract version `1.0`, SHA-256 `61271cc5bf6dfb60c02c581621136cda5ba546b6743694375e8aa7a1438015a8`;
- strict local validator: passed;
- named committed evidence digests: 6 of 6 matched.

This accepts the bytes as a conforming synthetic contract, not as tested team compatibility. The producer correctly declares `compatibilityStatus: example-only-not-tested`; the applicability, local ADR and consumer-rerun steps above remain open.

## Remaining applicability work

The producer has supplied a real committed manifest and all six named evidence files; the technical contract and digest prerequisite is complete. Broader adoption remains `not tested` until this payments repository evaluates domain applicability, records the resulting local decision and reruns only the relevant payments checks. No learner or cohort pilot, runtime coupling, or invented manual-review gate is required.
