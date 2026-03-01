# Adapter Test Matrix - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

Key takeaways:

- Parity and determinism are non-negotiable.
- Policy mapping must be verifiable.
- Data/quality/governance checks are first-class.

| Area           | Goal                                                                  | Applies             | Notes                                                  |
| -------------- | --------------------------------------------------------------------- | ------------------- | ------------------------------------------------------ |
| Graph/Parity   | determinism, local parity                                             | all                 | topological order, fixture outputs                     |
| Context/Policy | context binding, policy semantics                                     | all + CI            | override keys, trigger/backfill rules                  |
| Reliability    | retry mapping, failure mapping                                        | all                 | Failure raises                                         |
| Resources      | parallel fan-out, resource mapping, SLA mapping                       | orchestrators       | no cross-step races, pool/queue match, breach triggers |
| Data           | quality gating, schema validation, lineage export, observability SLIs | adapters            | edge count match, freshness/volume                     |
| Connectors     | SQL/DDB execution, source/sink parity                                 | IO/SQL/DDB          | rows/counts, keys resolved                             |
| Governance     | redaction                                                             | governance adapters | no sensitive logs                                      |

## Integration Test Samples (Minimal)

> **Goal**: Offer concrete test examples for non-orchestrator integrations.

| Capability        | Test name (example)             | Assertion focus              | Evidence artifact    | Tier gate   |
| ----------------- | ------------------------------- | ---------------------------- | -------------------- | ----------- |
| Streaming         | `test_stream_checkpoint_resume` | checkpoint resume + lag emit | checkpoint snapshot  | Gold/Silver |
| Feature store/ML  | `test_feature_pit_snapshot`     | PIT join correctness         | PIT dataset snapshot | Gold        |
| BI/semantic layer | `test_bi_model_metadata`        | `bi.*` + catalog alignment   | BI model snapshot    | Gold/Silver |
| Data APIs/sharing | `test_api_audit_events`         | audit events + SLA fields    | audit log extract    | Gold/Silver |

Notes:

- These tests validate the adapter layer only; engines remain external.
- Store evidence snapshots in CI artifacts.
- Tier gates align with Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)).
