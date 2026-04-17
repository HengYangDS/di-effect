# Tasks: GitLab CI Convergence

---

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-04-17

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the slice is limited to GitLab/local CI convergence plus direct-entrypoint
  bootstrap recovery for the touched scripts.
- [x] 0.2 Route proof-lane behavior to `proof-lane-execution` and direct script/runtime fallback
  behavior to `runtime-boundary-loading`.
- [x] 0.3 Record the design choice to reuse tracked repo-local proof and runtime surfaces instead
  of adding a parallel recovery workflow.

---

## Implementation

- [x] 1.1 Converge hosted and local CI matrices, bootstrap dependency selection, hosted diff-aware
  MCP provider escalation, and universal-gate defaults on the maintained proof slice.
- [x] 1.2 Add the missing tracked runtime dependencies and compatibility fixes required by the
  converged CI slice.
- [x] 1.3 Restore direct `python scripts/...` bootstrap behavior for the touched generate,
  maintenance, and run entrypoints without moving canonical logic out of packages.
- [x] 1.4 Prevent nested non-checkout skill-discovery roots from resolving sibling worktree
  artifacts.

---

## Validation

- [x] 2.1 Run targeted entrypoint bootstrap and regression tests for the touched scripts.
- [x] 2.2 Run the local fast CI path after the convergence changes.
- [x] 2.3 Fix changed-scope `mypy` regressions in the repo-local MCP smoke/config wrappers and
  their unit coverage so the hosted `policy` lane stays green on script-only diffs.
- [x] 2.4 Heal the compat import-fallback proof harness so Python 3.6-3.13 matrix jobs keep
  asserting missing-backport behavior instead of failing inside the test shim itself.
- [x] 2.5 Re-run pre-commit/commit gates, push `dev`, and confirm the hosted GitLab pipeline for
  the new head.
