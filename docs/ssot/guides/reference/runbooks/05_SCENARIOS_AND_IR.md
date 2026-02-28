# Runbook: Scenarios + IR

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Overview](../../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Examples + Scenarios

| ID      | Command                                                             | Purpose                                     | Outputs                           | Notes                                                                                                                                                              |
| ------- | ------------------------------------------------------------------- | ------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RUN-20  | `python -m scripts.run.run_examples`                                | Core example sweep                          | stdout                            | Uses repo `PYTHONPATH`; add `--verbose-output` to print it; add `--evidence-tag <tag>` for `var/evidence/<tag>/examples.log`.                                      |
| RUN-21  | `python -m scripts.run.run_data_platform_examples`                  | Data platform PoCs                          | stdout + `var/` outputs           | Add `--include-e2e` for quant daily flow; use `--evidence-tag <tag>` to snapshot logs in `var/evidence/<tag>/data-platform-examples.log` (JSON summary alongside). |
| RUN-21A | `python -m scripts.run.run_data_platform_golden_path --run-id <id>` | Data platform golden path (fundamental PIT) | `var/artifacts/golden_path/<id>/` | Use `--artifacts-dir` to override base; add `--clean` to reset run dir; add `--evidence-tag <tag>` for `var/evidence/<tag>/data-platform-golden-path.log`.         |
| RUN-22  | `python -m scripts.run.run_wsgi_service --smoke-test`               | WSGI example smoke                          | stdout                            | Uses `--port 0` by default; add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`.                                                                  |
| RUN-23  | `python -m scripts.run.run_wsgi_service`                            | Run WSGI example service                    | stdout                            | Use `--smoke-test` for smoke (RUN-22); add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`.                                                       |
| RUN-80  | `python -m <module>`                                                | Run a single module entrypoint              | stdout                            | Use modules under `examples.core`, `examples.data_platform`, or a CLI module such as `pipeline_runner`.                                                            |

---

## IR + Governance

| ID     | Command                                                                                | Purpose                         | Outputs                           | Notes                                                                                            |
| ------ | -------------------------------------------------------------------------------------- | ------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------ |
| RUN-84 | `python -m scripts.run.run_data_platform_examples`                                     | Emit IR artifacts               | stdout + `var/` outputs           | Add `--evidence-tag <tag>` to capture logs; use `DI_EFFECT_IR_CAS_ROOT` to redirect CAS storage. |
| RUN-85 | `python -m scripts.run.run_data_platform_golden_path --run-id <id>`                    | Emit IR artifacts (golden path) | `var/artifacts/golden_path/<id>/` | Add `--evidence-tag <tag>` to capture logs; use `DI_EFFECT_IR_CAS_ROOT` to redirect CAS storage. |
| RUN-86 | `python -m scripts.run.run_tests --pytest-args "tests/unit/di_effect_data/test_ir.py"` | IR unit tests                   | `var/reports/tests/`              | Uses the standard test runner; add `--evidence-tag <tag>` to capture logs.                       |

---
