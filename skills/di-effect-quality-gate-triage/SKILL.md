---
name: di-effect-quality-gate-triage
description: Triage repository quality gates in di-effect with a cached changed-scope to full escalation path. Use when tasks need gate selection, execution ordering, failure classification, and next rerun choice for tests, coverage, docs, lint, type checks, or policy runs; do not use for remote-only GitHub Actions or GitLab pipeline drift.
---

# DI Effect Quality Gate Triage

---

## Overview

Use this skill to choose the minimum correct local gate set, execute in a safe order, and classify
failures into actionable buckets. Keep signal quality high by avoiding unnecessary full-suite runs
until fast checks are stable.

---

## Workflow

1. Classify the change first.
1. Use `$di-effect-code-change-implementation` for code-heavy changes and
   `$di-effect-knowledge-surface-governance` for doc-only changes.
1. Choose a fast baseline gate:
1. Prefer `di-effect test run --fast` for code changes.
1. Prefer `di-effect docs check fast` for docs-only changes only when that command imports cleanly;
   otherwise run reachable narrow doc-governance checks and record the docs command-plane blocker.
1. For mixed/code-sensitive edits, use
   `di-effect policy run --profile fast-cached --working-tree-scope` as the default local-first
   baseline.
1. For Python module/public-private drift, run normalizer first, then the dedicated governance loop
   before broad reruns.
1. Escalate to hardened gates when fast checks pass:
1. Use `di-effect policy run --profile full-cached` for contract-sensitive or multi-surface closure
   after the cached fast profile is clean.
1. Use `di-effect test run` before final closure when code changed materially.
1. Triage failures by class:
1. Test failures: reproduce with focused pytest args or changed-test workflow.
1. Coverage-only failures: treat as a coverage gap, not a functional regression.
1. Docs/lint/type/policy failures: resolve by category and rerun only impacted gates first.
1. Capture a failure record before changing strategy.
1. Record exact command, exit status, first failing check, smallest reproducer, and next rerun
   scope.
1. Close with explicit evidence:
1. Report commands, exit status, and unresolved risk.
1. Keep temporary artifacts under `var/`.

---

## Decision Rules

- Do not lower repository coverage policy thresholds without explicit user approval.
- If all tests pass but coverage gate fails, use `--no-cov-fail` only for functional confirmation,
  and record strict coverage as an open blocker.
- Prefer command-level triage over broad reruns: rerun changed scope first, then full gates.
- For public/private or module-layout drift, run
  `di-effect repo normalize module-layout --apply --changed-only`,
  `di-effect repo check layout governed-python --changed-only`,
  `di-effect repo check layout python-blank-lines --changed-only`,
  `di-effect repo check layout module-layout --changed-only --no-cache`, `public-api-registry`,
  `private-symbol-access`, `public-private-alias-boundary`, and `exception-budget` before treating
  failures as generic lint.
- Prefer `di-effect policy run --profile fast-cached --working-tree-scope` before
  `di-effect policy run --profile full-cached` to reduce noisy failures and keep root-cause loops
  short.
- Use raw `--mode fast` or `--mode full` only when diagnosing policy profile resolution, cache
  behavior, or a missing profile surface; record that reason before treating the result as closure
  evidence.
- If `docs check`, `policy run`, or any public gate command fails before the gate starts, classify
  it as a command-plane import/runtime blocker and use reachable narrower checks as evidence.
- If failures cross architecture/public API boundaries, route back to SSOT/ADR updates before code
  closure.
- If the same gate passes locally or in emulators but fails only in remote GitHub Actions or a
  GitLab hosted pipeline, route to `$di-effect-ci-runtime-parity-diagnosis`.
- Stop broad reruns when the first failure is still unexplained; classify and narrow the failing
  lane first.

---

## References

- Gate matrix and failure playbook:
  [references/quality_gate_triage_reference.md][skill-quality-gate-triage-reference]

[skill-quality-gate-triage-reference]: references/quality_gate_triage_reference.md
