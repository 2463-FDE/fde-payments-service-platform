# CR-007: One cloud in full, with the intake pipeline

Source asset: [`fixtures/change-briefs/week-07-iac.json`](../../fixtures/change-briefs/week-07-iac.json).

## Learner objective

Pick one primary cloud and turn its planned profile in [`infra/profiles`](../../infra/profiles) into the smallest defensible Terraform and Ansible path, now including the Week 6 intake pipeline (broker, agent workers, model access as a secret reference, per-customer document store). The other cloud gets a placement memo; Both is stretch. Preserve local execution and do not apply infrastructure from this repository.

## Required decisions

- module and state boundaries;
- AWS and GCP service equivalence where it is real;
- secrets references and workload identity;
- cross-cloud egress, ordering and failure ownership in the Both profile;
- CI plan review, drift detection, teardown and cost assumptions.

## Minimum evidence

`terraform validate` and a saved plan for the primary cloud without apply, a CI job that runs the extraction eval set and blocks a merge on regression, an AI review of the plan diff approved by a person, Ansible check-mode evidence, infrastructure tests, and a placement memo. JSON placement maps are not IaC execution.
