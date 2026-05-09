# Design: converge-kernel-governed-surfaces

---

## Context

The kernel-convergence branch is converging the repository on boundary-only package roots and
package-owned runtime logic. The remaining drift is concentrated in governed surfaces that still
behave like local repair shells: scripts import defaults from sibling scripts, tests write TOML
fixtures directly, and residue survives until a policy gate catches it.

This is a kernel concern instead of a proof-capability split. The proof gates are the enforcement
mechanism, but the owner object is still the repository kernel surface that decides where runtime
defaults, helpers, and package boundaries live.

---

## Goals / Non-Goals

**Goals:**

- keep governed package roots boundary-only instead of forwarding implementation symbols
- move reusable diff-validation/profile compatibility logic into package-owned helpers without
  breaking the script-visible action-profile contract required by policy
- make tests and generated artifacts converge on canonical helper and authority surfaces
- record the active kernel-convergence slice in OpenSpec so changed-only policy proof remains
  explicit

**Non-Goals:**

- redesign the proof-baseline capability or move policy ownership out of existing repo-local checks
- eliminate every remaining kernel residue in one active change
- introduce compatibility wrappers around the new helper path

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec instructions <artifact>`
  - the live `openspec/specs/kernel/spec.md` owner surface

- Repo-local extensions retained:

  - action-profile AST contracts that require scripts to expose `_PROFILE_*` bindings and a direct
    `load_toml_pkgdata_profile_strict(...)` call
  - artifact-path-default, mapping-helper-usage, and changed-only policy gates
  - the local changed-files manifest used to scope `di-effect policy run --mode fast --changed-only`

- Rejected parallel workflow:

  - branch-local convergence without an OpenSpec change, because it leaves the code path active
    while the normative owner stays silent and `spec deltas` correctly fails

---

## Decisions

- Extend `kernel` rather than `proof-baseline`. The changed invariant is kernel-governed surface
  ownership and residue erasure; proof gates only detect violations of that invariant.
- Keep the action-profile loader skeleton in

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/rollout/validation.py
  ```

  The repository intentionally checks that shape directly, so the script continues to own the
  tracked `_PROFILE_ENV`, `_PROFILE_DEFAULT_REL`, `_PROFILE_PKGDATA_REL`, and `_PROFILE = ...`
  bindings.

- Extract only the reusable diff-validation compatibility/default logic into
  `di_effect_tooling.repo.autonomy.runtime.diff_validation`. This removes script-to-script default
  imports without hiding the script contract behind another wrapper layer.
- Require canonical helper usage in tests and governed package modules. TOML fixture writes must go
  through `tests._toml`, governed artifact/report paths must continue to resolve through shared
  artifact modules plus tracked profiles, and package roots stay boundary-only.
- Treat `repo.governance.universal-gate`, `repo.governance.report.universal-gate`, and the old
  governance-kernel registry extension as retired command-plane surfaces. Proof execution and
  collaboration profiles keep the same fail-closed guardrail intent through registered command-plane
  checks, explicit changed-scope governance facts, and registry-backed absence tests rather than by
  restoring a deleted command facade.
- Synchronize the local changed-files manifest with the new OpenSpec files and the files touched in
  this convergence slice so changed-only proof reflects the actual scope being judged.

---

## Risks / Trade-offs

- Risk: package-owned helper extraction drifts from the script contract and causes policy false
  negatives or false positives. Mitigation: keep the loader skeleton in the script, keep targeted
  script tests, and run the action-profile contract directly before `fast`.
- Risk: the active manifest omits newly touched convergence files, making changed-only proof
  incomplete. Mitigation: append the OpenSpec and code files touched in this slice before the final
  manifest-scoped policy run.
- Risk: the capability scope becomes too broad. Mitigation: route only the kernel-owned
  residue-erasure invariant here and leave unrelated proof-gate semantics in their existing
  capabilities.

---

## Migration Plan

- create the OpenSpec change and route it to `kernel`
- converge the remaining governed script/test surfaces on canonical helpers and tracked profile
  contracts
- regenerate affected derived artifacts and sync the local changed-files manifest
- validate with focused pytest, focused policy contracts, `openspec validate --changes`, and
  manifest-scoped `di-effect policy run --mode fast --changed-only`

---

## Open Questions

- whether the next kernel-convergence slice should keep extending this subject or split once the
  work moves beyond governed surface ownership into a different kernel invariant
