# CR-007: AWS, GCP and Both plan paths

Source asset: [`fixtures/change-briefs/week-07-iac.json`](../../fixtures/change-briefs/week-07-iac.json).

## Learner objective

Turn the planned profiles in [`infra/profiles`](../../infra/profiles) into the smallest defensible Terraform and Ansible paths. Preserve local execution and do not apply infrastructure from this repository.

## Required decisions

- module and state boundaries;
- AWS and GCP service equivalence where it is real;
- secrets references and workload identity;
- cross-cloud egress, ordering and failure ownership in the Both profile;
- CI plan review, drift detection, teardown and cost assumptions.

## Minimum evidence

`terraform validate`, saved plan summaries without apply, Ansible check-mode evidence, infrastructure tests, and a placement memo. JSON placement maps are not IaC execution.
