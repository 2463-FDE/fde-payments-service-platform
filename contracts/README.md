# Contracts

Runtime request validation lives in Pydantic. Runtime event construction lives in each service repository. These JSON Schemas mirror the committed v1 seams so teams can discuss compatibility and build broker tests without treating the local fixture as Kafka evidence.

| Contract | Owner | Consumers |
| --- | --- | --- |
| `payment-create.schema.json` | Payment initiation API | Web workbench and external callers |
| `events/payment-created-v1.schema.json` | Payment initiation | Ledger |
| `events/ledger-posted-v1.schema.json` | Ledger | Reconciliation and payment projection |
| `events/reconciliation-outcome-v1.schema.json` | Reconciliation | Payment projection |

## Compatibility rules

- Additive optional fields may remain v1 after consumer evidence.
- Removing, renaming, narrowing, changing units or changing semantic meaning requires a new topic version.
- Money remains integer cents in events and a decimal string or number with at most two decimal places at the request boundary.
- `eventKey` is the payment ID.
- `metadata.schemaVersion` is `1` for these topics.
- A schema file is documentation until CR-006 wires it into real producer and consumer compatibility checks.
