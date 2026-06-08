# Tasks: ci-quality-ruff-ignored-advisory-20260608

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-08

---

- [x] 1. Add a policy-backed `ruff-ignored-advisory` strict-audit mode.
- [x] 2. Extend the canonical Ruff wrapper with inline Ruff `--config` overrides.
- [x] 3. Build the ignored-selector advisory command with `lint.ignore = []`, selected ignored
  selectors, JSON output, and `--exit-zero`.
- [x] 4. Add deterministic summary and total/rule/path-root budgets for the ignored-selector
  advisory baseline.
- [x] 5. Include ignored-advisory inputs in strict-audit cache fingerprints, repo-state cache reuse,
  and policy preflight artifact checks.
- [x] 6. Add focused unit coverage for command assembly, cache inputs, policy loading, and preflight
  behavior.
- [x] 7. Update proof-baseline and proof-lane-execution specifications.
- [x] 8. Run Ruff lint/format, focused tests, strict advisory lanes, OpenSpec checks, and local
  closeout gates.
