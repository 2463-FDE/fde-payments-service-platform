# CR-010: Reversible rollout and final handoff

Source asset: [`fixtures/change-briefs/week-10-handoff.json`](../../fixtures/change-briefs/week-10-handoff.json).

## Learner objective

Plan a phased move from the local clearing fixture to a production adapter. Preserve in-flight evidence, define rollback triggers and deliver an operationally usable handoff.

## Required decisions

- migration unit and release freeze;
- smoke, regression and performance checks;
- observability and security sign-off;
- rollback threshold and duplicate-prevention check;
- final ownership, access and runbook transfer;
- ADR consolidation and client-facing explanation.

## Minimum evidence

A phased rollout and rollback plan, system-wide smoke and failure-drill results, consolidated ADR and runbook index, final ownership model and a handoff package another team can reproduce without private tools.

## Intake pipeline rollout

Run the intake pipeline in shadow mode beside the manual exception queue and compare results. Rollback is a kill switch that returns every document to the manual queue. The handoff names who owns the eval set, model costs and limits.
