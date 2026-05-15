# Tasks: land-dual-rail-governance-capability-runtime

---

## Status

- State: active
- Progress: 24/30 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Confirm current `dev` checkout state and create a linked `task/*` worktree for tracked
  changes.
- [x] 0.2 Inspect current OpenSpec state and confirm there are no active changes under
  `openspec/changes/` before this change.
- [x] 0.3 Inspect current docs and code evidence for Tao/kernel, DI+Effect core, governance
  contracts/effects, data/orchestration capability path, and py36+ portability.
- [x] 0.4 Inspect `task/kernel-convergence-design-prep` as a design input and classify which parts
  can be absorbed under py36+ LTS.
- [x] 0.5 Scaffold this OpenSpec change on a current-base task worktree.

---

## Design Landing

- [x] 1.1 Record the current fact boundary and evidence ledger in `design.md`.
- [x] 1.2 Define the py36-compatible final dual-rail fabric and its user-facing mental model.
- [x] 1.3 Record design decisions with both documentation evidence and code evidence.
- [x] 1.4 Record current gaps, including governance runtime incompleteness and ADR-003 vs code
  mismatch in core computation variants.
- [x] 1.5 Record the design-prep absorption ledger: absorb truth classes, epoch gates, gap
  registers, and target-checking discipline; reject direct P312/root-script/package-repartition
  absorption.
- [x] 1.6 Record the implementation roadmap with phase order, proof obligations, and estimated work
  size.
- [x] 1.7 Record the public experience contract for profiles, packs, explicit run modes, proof, and
  evidence so users are not forced to understand package topology first.
- [x] 1.8 Record the coordination closeout precondition for mutation-capable governance runtime.
- [x] 1.9 Refresh the fact boundary after `dev` advanced to `1367237f5` and the active dirty peer
  changed from hosted CI repair to `task/fix-adr-versioning`.

---

## Spec Deltas

- [x] 2.1 Add the `kernel` delta for the dual-rail fabric and governance runtime closure.
- [x] 2.2 Add the `data-platform` delta for current-vs-target support claims and quant platform
  capability grounding.
- [x] 2.3 Add the `pipeline-ir` delta for the capability compiler/lowering spine.
- [x] 2.4 Add profile/pack/user-experience and coordination-preflight constraints to the `kernel`
  and `data-platform` deltas.

---

## Validation

- [x] 3.1 Run `di-effect repo openspec check change-completeness`.
- [x] 3.2 Run `di-effect repo openspec official validate --changes` if the local OpenSpec
  environment is available.
- [x] 3.3 Run `di-effect repo check portability py36 --changed-only`.
- [x] 3.4 Run `di-effect repo check governance convergence-shape --strict`.
- [x] 3.5 Run `di-effect repo check governance agent-directives`.
- [x] 3.6 Review the final diff for accidental root `scripts/`, P312-current-fact claims, or
  forwarding/alias shell patterns.

---

## Follow-up Implementation Slices

- [ ] 4.1 Open a follow-up change for `GovernanceTransitionRuntime`: plan -> scan -> mutate -> prove
  -> persist -> project.
- [ ] 4.2 Open a follow-up change for capability pack manifests and the data-platform current-vs-
  target gap register in active docs.
- [ ] 4.3 Open a follow-up change for external project governance profiles and evidence sinks.
- [ ] 4.4 Open a follow-up change for core computation variant alignment with ADR-003.
- [ ] 4.5 Close out `task/fix-coordination-carriers-and-preflight` after the peer worktree state is
  resolved, explicitly paused, or otherwise accounted for, then rerun compact dry-run and decide
  whether real Chronicle compaction is safe.
- [ ] 4.6 Open a follow-up change for a guided CLI/API experience over profiles, packs, run modes,
  proof, and evidence.
