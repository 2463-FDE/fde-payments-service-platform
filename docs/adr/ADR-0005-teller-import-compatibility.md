# ADR-0005: Carry the teller-import history as a frozen compatibility obligation

- Status: accepted
- Date: 2026-10-30

## Context

A believable inherited payment platform is never greenfield data. Morrowfield (fictional) cut over from a teller system in 1996; the batch that survived the cutover has whole-dollar amounts, retired masked formats, teller memo codes, journals archived to microfiche, and one exception nobody resolved before the old system was switched off.

## Decision

Seed that batch into the payment store as `schema_rev = 1` rows with `source_system = 'teller-import'` and freeze it: state transitions raise, the rows never produce events, setup never rewrites them, and every surface — API, statement totals, workbench, legacy branch terminal — must render the original shapes verbatim. The frozen public v1 keys in `contracts/public/v1` plus `tests/test_legacy_teller_import.py` make the obligation executable.

## Consequences

- Modernization work inherits real constraints: schema changes, new transports and hardened identity must coexist with rev-1 data instead of deleting it.
- The masked-format pattern `****NNNN` is not universally true, which breaks naive validation assumptions on purpose.
- `pay_teller_000455` is a known cross-store inconsistency (an exception with no reconciliation record); deciding its fate is team judgment work, not a bug in the starter.
- The history is synthetic and small; it stands in for migration-era data without copying any real records.
