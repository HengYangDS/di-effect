---
name: di-effect-quality-gate-triage
description: Run and triage repository quality gates in di-effect with an explicit fast-to-full escalation path. Use when tasks need gate selection, execution ordering, and root-cause diagnosis for failures in tests, coverage, docs, lint, type checks, or policy runs (for example RUN-01, RUN-10, RUN-11, RUN-12, RUN-16, RUN-90, RUN-91, RUN-92).
---

# di-effect Quality Gate Triage

---

## Overview

Use this skill to choose the minimum correct gate set, execute in a safe order, and classify
failures into actionable buckets. Keep signal quality high by avoiding unnecessary full-suite runs
until fast checks are stable.

---

## Workflow

1. Classify the change first.
1. Use `$di-effect-feature-delivery` for code-heavy changes and `$di-effect-ssot-doc-governance`
   for doc-only changes.

1. Choose a fast baseline gate:
1. Prefer `python -m scripts.run.run_tests --fast` for code changes.
1. Prefer `python -m scripts.run.run_doc_checks_fast` for docs-only changes.
1. For mixed/code-sensitive edits, use `python -m scripts.run.run_policy --mode fast --changed-only`
   as the default local-first baseline.

1. Escalate to hardened gates when fast checks pass:
1. Use `python -m scripts.run.run_policy --mode full` for contract-sensitive or multi-surface
   updates.

1. Use `python -m scripts.run.run_tests` before final closure when code changed materially.
1. Triage failures by class:
1. Test failures: reproduce with focused pytest args or changed-test workflow.
1. Coverage-only failures: treat as a coverage gap, not a functional regression.
1. Docs/lint/type/policy failures: resolve by category and rerun only impacted gates first.
1. Close with explicit evidence:
1. Report commands, exit status, and unresolved risk.
1. Keep temporary artifacts under `var/`.

---

## Decision Rules

- Do not lower repository coverage policy thresholds without explicit user approval.
- If all tests pass but coverage gate fails, use `--no-cov-fail` only for functional confirmation,
  and record strict coverage as an open blocker.

- Prefer command-level triage over broad reruns: rerun changed scope first, then full gates.
- Prefer `run_policy --mode fast --changed-only` before `run_policy --mode full` to reduce noisy
  failures and keep root-cause loops short.

- If failures cross architecture/public API boundaries, route back to SSOT/ADR updates before code
  closure.

---

## References

- Gate matrix and failure playbook:
  [references/quality_gate_reference.md](references/quality_gate_reference.md)
