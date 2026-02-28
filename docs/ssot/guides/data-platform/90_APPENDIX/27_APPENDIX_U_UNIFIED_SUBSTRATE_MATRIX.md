# Appendix U: Unified Substrate Matrix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Show the shared contracts across data, ML, research, BI, and AI.

Key takeaways:

- All scenarios share the same spec/plan/runtime substrate.
- Scenario-specific keys are additive (for example, `feature.*`, `bi.*`, `rag.*`).

| Contract                                         | Data platform | ML platform              | Strategy research  | BI/analytics             | AI integration        |
| ------------------------------------------------ | ------------- | ------------------------ | ------------------ | ------------------------ | --------------------- |
| Spec/Plan (PipelineSpec/StepSpec)                | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Metadata policy registry                         | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Runtime context (run_id, schedule_time, attempt) | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Dataset identity + lineage                       | Shared        | Shared (features/labels) | Shared (backtests) | Shared (semantic models) | Shared (RAG datasets) |
| Adapter parity + Result boundary                 | Shared        | Shared                   | Shared             | Shared                   | Shared                |

Notes:

- Use `feature.*` and `training.*` for ML, `universe.*`/`signal.*` for research, `bi.*` for BI, and
  `rag.*`/`prompt.*` for AI.

---
