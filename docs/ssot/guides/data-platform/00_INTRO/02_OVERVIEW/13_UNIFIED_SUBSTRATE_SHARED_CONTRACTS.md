# Unified Substrate (Shared Contracts)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Re-state the common base after scenario expansion.

Shared contracts (SSOT):

- **Spec/Plan**: PipelineSpec/StepSpec and compiled plan order remain deterministic.
- **Metadata**: policy registry keys are the single policy surface for all scenarios.
- **Runtime context**: run_id/task_id/schedule_time/attempt/upstream_tasks are universal.
- **Event envelope**: hooks emit structured data, not logs or side effects.
- **Dataset identity**: stable dataset naming + versioning anchors lineage and audit.
- **Adapter parity**: local run semantics match orchestration exports.
