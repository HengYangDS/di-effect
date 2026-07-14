# Tasks: land-dual-rail-governance-capability-runtime

---

## Status

- State: archived
- Progress: 24/24 completed
- Last Updated: 2026-05-16

---

## Change Preparation

- [x] 0.1 Confirm current `dev` checkout state and create a linked `task/*` worktree for tracked
  changes.
- [x] 0.2 Inspect current OpenSpec state and confirm there are no active changes under
  `openspec/changes/` before this change.
- [x] 0.3 Inspect current docs and code evidence for Tao/kernel, DI+Effect core, governance
  contracts/effects, data/orchestration capability path, and runtime floor portability.
- [x] 0.4 Inspect `task/target-design-extraction corpus` as a design input and classify which parts
  can be absorbed under current runtime line.
- [x] 0.5 Scaffold this OpenSpec change on a current-base task worktree.

---

## Design Landing

- [x] 1.1 Record the current fact boundary and evidence ledger in `design.md`.
- [x] 1.2 Define the current-runtime-compatible final dual-rail fabric and its user-facing mental
  model.
- [x] 1.3 Record design decisions with both documentation evidence and code evidence.
- [x] 1.4 Record current gaps, including governance runtime incompleteness and ADR-003 vs code
  mismatch in core computation variants.
- [x] 1.5 Record the extraction corpus absorption ledger: absorb truth classes, epoch gates, gap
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
- [x] 3.3 Run `di-effect repo check portability runtime-floor --changed-only`.
- [x] 3.4 Run `di-effect repo check governance convergence-shape --strict`.
- [x] 3.5 Run `di-effect repo check governance agent-directives`.
- [x] 3.6 Review the final diff for accidental root `scripts/`, P312-current-fact claims, or
  forwarding/alias shell patterns.

---

## Follow-up Ledger

The archived implementation checklist above is complete. The original downstream follow-up queue is
kept here as historical context rather than unfinished archive tasks:

- `GovernanceTransitionRuntime` follow-up landed through follow-up transition runtime slices.
- Capability pack manifests and data-platform current-vs-target support landed through follow-up
  capability contract and readiness slices.
- External project governance profiles and evidence sinks landed through follow-up governance
  runtime slices.
- Core computation variant alignment remains governed by ADR-003 evidence and is not an open task in
  this archived change.
- The coordination-carrier closeout blocker is resolved by the current worktree audit: no dirty CI
  task worktree is registered, and `extraction corpus` remains an explicit retained worktree.
- Guided profile, pack, run-mode, proof, and evidence UX landed through follow-up profile-template,
  profile-check, readiness, and capability-contract slices.
