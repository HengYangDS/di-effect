# Quality Gate Reference

---

## Gate Selection Matrix

| Change type                    | Fast baseline                                                 | Hardened closure gate                                         |
| ------------------------------ | ------------------------------------------------------------- | ------------------------------------------------------------- |
| Single-package Python change   | `python -m scripts.run.run_tests --fast`                      | `python -m scripts.run.run_tests`                             |
| Multi-package code change      | `python -m scripts.run.run_changed_tests`                     | `python -m scripts.run.run_tests`                             |
| Docs/SSOT-only update          | `python -m scripts.run.run_doc_checks_fast`                   | `python -m scripts.run.run_policy --mode fast --changed-only` |
| Contract/API/architecture risk | `python -m scripts.run.run_policy --mode fast --changed-only` | `python -m scripts.run.run_policy --mode full`                |
| Lint/type policy drift         | `python -m scripts.run.run_mypy` + `ruff check/format`        | `python -m scripts.run.run_policy --mode full`                |

### Canonical Commands

```bash
# Policy
python -m scripts.run.run_policy --mode fast --changed-only
python -m scripts.run.run_policy --mode fast
python -m scripts.run.run_policy --mode full

# Tests
python -m scripts.run.run_tests --fast
python -m scripts.run.run_tests
python -m scripts.run.run_tests --no-cov-fail
python -m scripts.run.run_changed_tests

# Docs
python -m scripts.run.run_doc_checks_fast
python -m scripts.run.run_docs

# Type/lint
python -m scripts.run.run_mypy
python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py
python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py
```

### Failure Classification

| Symptom                                    | Meaning                                 | First response                                                                    |
| ------------------------------------------ | --------------------------------------- | --------------------------------------------------------------------------------- |
| Tests failing                              | Functional regression or flaky behavior | Reproduce with targeted pytest args, fix root cause, rerun fast gate              |
| Tests passing but coverage threshold fails | Coverage debt blocker                   | Keep threshold unchanged, capture blocker, add/adjust tests in uncovered hotspots |
| `run_policy` failure                       | Contract/policy mismatch                | Inspect failing check output, apply smallest compliant fix, rerun impacted gate   |
| Doc checks failing                         | Link/metadata/format issue              | Fix docs directly, rerun `run_doc_checks_fast` before full policy                 |
| Mypy or Ruff failure                       | Static quality violation                | Fix type/lint issue, rerun tool-specific command before policy                    |

### Coverage-Only Blocker Playbook

1. Confirm functional state:
1. Run `python -m scripts.run.run_tests --no-cov-fail`.
1. Capture strict state:
1. Run `python -m scripts.run.run_tests` and record fail-under output.
1. Plan remediation:
1. Identify uncovered hotspots from coverage report.
1. Add targeted tests in the smallest affected modules first.
1. Re-run strict tests until fail-under passes.
