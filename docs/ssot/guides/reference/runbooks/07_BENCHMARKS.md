# Runbook: Benchmarks

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Overview](../../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Benchmarks

| ID      | Command                                           | Purpose                                   | Outputs                      | Notes                                                                            |
| ------- | ------------------------------------------------- | ----------------------------------------- | ---------------------------- | -------------------------------------------------------------------------------- |
| RUN-38  | `python -m scripts.run.run_benchmarks`            | Run pytest benchmarks with repo defaults. | `var/benchmarks/latest.json` | Uses repo defaults for pytest-benchmark storage under `var/benchmarks`.          |
| RUN-39  | `python -m scripts.benchmarks.baseline save <id>` | Save benchmark baseline snapshot.         | `var/benchmarks/.baseline/`  | Requires `latest.json`; updates `current.json` to point at the saved baseline.   |
| RUN-39A | `python -m scripts.benchmarks.compare --fail`     | Compare benchmarks against baseline.      | stdout                       | Requires `var/benchmarks/.baseline/current.json`; exits non-zero on regressions. |

---
