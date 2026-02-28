# Terminology Alignment

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

| Term                          | Meaning                                                                | Used in                        |
| ----------------------------- | ---------------------------------------------------------------------- | ------------------------------ |
| Spec determinism              | PipelineSpec build/compile yields stable step/edge order               | ADR-034, determinism tests     |
| Deterministic export ordering | Adapter exports are stable and ordered with deterministic tie-breakers | ADR-035, export ordering tests |
| Local parity                  | Local Injector run behavior matches adapter export semantics           | Guide parity matrix            |
| Adapter parity                | Cross-orchestrator exports preserve the same semantics                 | ADR-035 parity tests           |
| Validation profile            | Named policy profile (base/governance) applied in CI                   | ADR-034/035                    |
| Strict validation             | CI mode: invalid metadata -> error; runtime warns                      | ADR-034/035                    |
| Runtime context               | Normalized run_id/task_id/schedule_time/attempt/upstream_tasks         | ADR-035, adapter guidance      |
| Export artifact               | Orchestrator-neutral export summary for tests and audit                | ADR-035                        |

---
