# Quality Gate Triage Reference

---

## Contents

- [Gate Selection Matrix](#gate-selection-matrix)
- [Tool Ownership Boundary](#tool-ownership-boundary)
- [Canonical Commands](#canonical-commands)
- [Failure Classification](#failure-classification)
- [Failure Record](#failure-record)
- [Coverage-Only Blocker Playbook](#coverage-only-blocker-playbook)

## Gate Selection Matrix

| Change type                    | Fast baseline                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Hardened closure gate                                             |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Single-package Python change   | `di-effect test run --fast`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | `di-effect test run`                                              |
| Multi-package code change      | `di-effect test changed --working-tree-scope`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | `di-effect test run`                                              |
| Docs/SSOT-only update          | `di-effect docs check fast` when import-clean; otherwise `di-effect docs check governance naming` + `di-effect docs check governance registry-validation`                                                                                                                                                                                                                                                                                                                                                                                    | `di-effect policy run --profile fast-cached --working-tree-scope` |
| Contract/API/architecture risk | `di-effect policy run --profile fast-cached --working-tree-scope`                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | `di-effect policy run --profile full-cached`                      |
| Python public/private boundary | `di-effect repo normalize module-layout --apply --changed-only` + `di-effect repo check layout governed-python --changed-only` + `di-effect repo check layout python-blank-lines --changed-only` + `di-effect repo check layout module-layout --changed-only --no-cache` + `di-effect repo check governance public-api-registry` + `di-effect repo check boundaries private-symbol-access --changed-only` + `di-effect repo check governance public-private-alias-boundary` + `di-effect repo check governance exception-budget --base HEAD` | `di-effect policy run --profile full-cached`                      |
| Lint/type policy drift         | `di-effect repo check quality mypy --no-daemon` + `di-effect repo check quality ruff check packages tests examples tools docs conftest.py sitecustomize.py` + `di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py`                                                                                                                                                                                                                                                             | `di-effect policy run --profile full-cached`                      |

If a preferred baseline command cannot import, stop using it as validation evidence. Record the
exact import/runtime blocker and use the smallest reachable command in the same lane before
escalating.

Remote GitHub Actions or GitLab hosted pipeline failures are not ordinary gate-selection problems
when the same local gate or emulator does not reproduce them. Route those to
`$di-effect-ci-runtime-parity-diagnosis` with the provider run evidence.

### Tool Ownership Boundary

Use [quality assurance tool selection][guide-quality-assurance-tool-selection] as the SSOT for
blocking tools and replacement criteria. Gate triage may add faster advisory lanes, but it must not
promote a tool to blocking status until the candidate preserves the incumbent semantic contract and
has zero unresolved diagnostic drift in this repository.

- Keep Ruff as the Python lint and format owner.
- Keep mypy as the blocking Python type-contract owner.
- Use ty or Pyrefly only as canary lanes until parity evidence closes their repo diagnostics.
- Keep Vale as the prose semantic owner for repo-specific terminology and policy rules.
- Treat orchestration swaps such as faster pre-commit runners as runner changes only; they must not
  change gate semantics.

### Canonical Commands

```bash
# Policy
di-effect policy run --profile fast-cached --working-tree-scope
di-effect policy run --profile full-cached

# Policy profile fallback or diagnosis only
di-effect policy run --mode fast --working-tree-scope
di-effect policy run --mode full

# Python module/public-private governance
di-effect repo normalize module-layout --apply --changed-only
di-effect repo check layout governed-python --changed-only
di-effect repo check layout python-blank-lines --changed-only
di-effect repo check layout module-layout --changed-only --no-cache
di-effect repo check governance public-api-registry
di-effect repo check boundaries private-symbol-access --changed-only
di-effect repo check governance public-private-alias-boundary
di-effect repo check governance exception-budget --base HEAD

# Tests
di-effect test run --fast
di-effect test run
di-effect test run --no-cov-fail
di-effect test changed --working-tree-scope

# Docs
di-effect docs check fast
di-effect docs check governance naming
di-effect docs check governance registry-validation
di-effect docs sync design-doc-counts --check
di-effect docs build

# Type/lint
di-effect repo check quality mypy --no-daemon
di-effect repo check quality ruff check packages tests examples tools docs conftest.py sitecustomize.py
di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py
```

### Failure Classification

| Symptom                                    | Meaning                                 | First response                                                                              |
| ------------------------------------------ | --------------------------------------- | ------------------------------------------------------------------------------------------- |
| Tests failing                              | Functional regression or flaky behavior | Reproduce with targeted pytest args, fix root cause, rerun fast gate                        |
| Tests passing but coverage threshold fails | Coverage debt blocker                   | Keep threshold unchanged, capture blocker, add/adjust tests in uncovered hotspots           |
| `di-effect policy run` failure             | Contract/policy mismatch                | Inspect failing check output, apply smallest compliant fix, rerun impacted gate             |
| Public command import failure              | Command-plane/runtime mapping blocker   | Record traceback head, verify `--help`, and use reachable narrower commands                 |
| Doc checks failing                         | Link/metadata/format issue              | Fix docs directly, then rerun `docs check fast` if import-clean or narrow governance checks |
| Repeated Vale/prose output                 | Gate-output aggregation noise           | Identify whether the duplicate comes from chunked docs, strict audits, or Vale itself       |
| Hook timing budget overrun                 | Gate feedback loop cost residual        | Use hook timing and matching policy timing detail to classify slow stages before rerunning  |
| Mypy or Ruff failure                       | Static quality violation                | Fix type/lint issue, rerun tool-specific command before policy                              |

### Failure Record

Before changing strategy, capture:

- Command and full argv.
- Exit status.
- First failing check or test node.
- Smallest reproducer to run next.
- Whether failure is functional, coverage-only, environment/import, docs, lint, type, or policy.
- Next rerun scope and reason.

If the command plane fails before the target gate starts, classify it as an import/runtime blocker
for that command surface, not as a failure of the underlying policy.

If Vale/prose lines appear more than once, preserve the first semantic diagnostic and classify the
extra emission path before changing tooling. Chunked docs checks, strict quality audit aggregation,
and Vale's own output are separate causes. Only route to `$di-effect-ci-runtime-parity-diagnosis`
when the repeated semantic finding appears only in hosted CI and local or emulator evidence cannot
reproduce it.

If `skill-scan` reports `quality_gate_timing_residual_evidence`, treat it as an existing
quality-gate triage residual. Preserve the hook budget row, matching policy timing context, cache
mix, and slowest step labels before changing policy profiles, hook budgets, cache behavior, or
parallelization.

### Coverage-Only Blocker Playbook

1. Confirm functional state:
1. Run `di-effect test run --no-cov-fail`.
1. Capture strict state:
1. Run `di-effect test run` and record fail-under output.
1. Plan remediation:
1. Identify uncovered hotspots from coverage report.
1. Add targeted tests in the smallest affected modules first.
1. Re-run strict tests until fail-under passes.

[guide-quality-assurance-tool-selection]: ../../../rules/guidelines/decision/quality-assurance.md#tool-selection
