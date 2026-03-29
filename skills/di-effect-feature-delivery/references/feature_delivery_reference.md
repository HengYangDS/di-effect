# Feature Delivery Reference

---

## Scope Checklist

- Target paths are mostly under [`packages/`](../../../packages/),
  [`scripts/`](../../../scripts/README.md), [`tests/`](../../../tests/),
  [`examples/`](../../../examples/README.md), or [`tools/`](../../../tools/README.md).

- Generated outputs are routed to `var/` only.
- Package boundary changes are explicit and justified.

---

## Gate Selection Matrix

| Change type                      | Minimum checks                                                                                                                                                                                                                              | Hardened checks                                    |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| Single-module code edit          | `python -m scripts.run.run_tests --fast`                                                                                                                                                                                                    | `python -m scripts.run.run_tests`                  |
| Multi-module/package code edit   | `python -m scripts.run.run_changed_tests`                                                                                                                                                                                                   | `python -m scripts.run.run_tests`                  |
| Public API / architecture impact | `python -m scripts.run.run_policy --mode fast --changed-only`                                                                                                                                                                               | `python -m scripts.run.run_policy --mode full`     |
| Tooling/lint/type changes        | `python -m scripts.run.run_mypy` + `python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py` + `python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py` | Add `python -m scripts.run.run_policy --mode full` |

---

## Canonical Commands

```bash
# Full policy gate
python -m scripts.run.run_policy

# Changed-only fast policy gate
python -m scripts.run.run_policy --mode fast --changed-only

# Default tests
python -m scripts.run.run_tests

# Fast tests
python -m scripts.run.run_tests --fast

# Changed tests
python -m scripts.run.run_changed_tests

# Type/lint/format checks
python -m scripts.run.run_mypy
python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py
python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py
```

---

## Stop Conditions

- Scope is ambiguous across unrelated packages and no clear task split exists.
- Public API or architecture contract is changing without SSOT/ADR alignment.
- The required environment for meaningful validation is unavailable and no safe fallback exists.
