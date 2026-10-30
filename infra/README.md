# Planned deployment profiles

These JSON files preserve the Week 7 AWS, GCP, and Both paths without pretending infrastructure exists.

- They are placement maps, not Terraform modules.
- `plannedOnly` is always `true`.
- No apply, remote state, cloud credential, hosted broker, or spend is part of the starter.
- The unsolved work is defined in [CR-007](../docs/change-requests/CR-007-iac.md).

The profiles name candidate services only to keep service boundaries and plan evidence comparable. Teams must defend the final resource choices against the curriculum, cost, state, identity, egress, and teardown constraints.
