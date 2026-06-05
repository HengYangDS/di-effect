---
Status: stable
Date: 2026-04-14
---

# Cross-Agent Coordination

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)][ref-1]

## Cross-Agent Coordination

Evidence locations:

- `var/evidence/2026-02-26_ir_stage_foundation_pipeline_ir/` (pipeline IR + hashes)
- `var/evidence/2026-02-26_ir_stage_foundation_query_ir_logical/` (Substrait logical IR artifacts)

Pause and resume rules:

- Pause if audit envelope fields are missing in any run.
- Resume when envelope checks pass and hashes are stable across runs.

Rollback rules:

- Roll back to the prior release if IR emission causes regressions.
- Preserve CAS artifacts for audit even on rollback.

[ref-1]: ../../archive/ir-001-execution-plan.md
