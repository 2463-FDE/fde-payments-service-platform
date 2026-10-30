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

## Genuine remaining prerequisite

The final compatibility result depends on the other repository producing a real manifest and evidence set. Independent implementation here is complete without it, but final cross-project alignment must remain `not tested` until that check occurs.
