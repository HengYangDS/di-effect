# Tasks: converge-kernel-governed-surfaces

---

## Status

- State: archived
- Progress: 14/14 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the scope is kernel-governed surface convergence, not a new proof capability.
- [x] 0.2 Route the delta directly to `kernel` and keep the subject stable as
  `kernel-governed-surfaces`.
- [x] 0.3 Record the boundary decision for script-visible action-profile loaders versus
  package-owned reusable helpers.

---

## Implementation

- [x] 1.1 Remove remaining forwarding or ad hoc governed-surface residue from the active
  package/script/test slice.
- [x] 1.2 Introduce the package-owned diff-validation runtime helper and cut the script-to-script
  default import path.
- [x] 1.3 Converge TOML fixture writes, artifact defaults, and DocOS/OpenSpec side effects on the
  canonical helper and authority surfaces.
- [x] 1.4 Retire live spec references that required the deleted universal-gate command/report
  surfaces and align proof semantics with registered command-plane gates.
- [x] 1.5 Add command-plane registry absence coverage for retired governance-kernel and
  universal-gate command IDs.

---

## Validation

- [x] 2.1 Run focused pytest for `run_diff_validation`, `run_single_agent_orchestrator`, and
  `repo_path_bootstrap`.
- [x] 2.2 Run focused policy contracts for mapping-helper usage, action-profile contracts, and
  artifact-path defaults.
- [x] 2.3 Run `openspec validate --changes`.
- [x] 2.4 Re-run focused registry/spec validation for retired command-surface absence.
- [x] 2.5 Re-run manifest-scoped `di-effect policy run --mode fast --changed-only` after syncing the
  local changed-files manifest.

---

## Closeout

- [x] 3.1 Archive the change after integration once the wider kernel-convergence branch closes.
