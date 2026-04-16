# Tasks: Fix GitLab CI fast gates

---

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-16

---

## Completed Work

---

## Root-Cause Repairs

- [x] 1.1 Repair MCP repo-package dependency closure installation.
- [x] 1.2 Align local GitLab CI bootstrap with hosted pipeline bootstrap.
- [x] 1.3 Harden GitLab validator backend selection for host/remote drift.
- [x] 1.4 Sync repo-root layout policy with current governed root artifacts.

---

## Follow-On Gate Repairs

- [x] 2.1 Refresh the dev lockfile to include required fast-gate tools.
- [x] 2.2 Repair package-data-layout violations found by the fast gate.
- [x] 2.3 Repair ADR code-link registry drift.
- [x] 2.4 Regenerate required compliance and DocOS artifacts.

---

## Validation

- [x] 3.1 Re-run targeted tooling tests covering MCP venv closure and GitLab validator runtime.
- [x] 3.2 Re-run `scripts.run.run_ci_pipeline --mode fast` and confirm the fast gate is fully green.
