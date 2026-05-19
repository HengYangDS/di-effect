# Design: dual-rail-next-wave-closure

---

## Design Commitments

The next wave keeps the existing dual-rail substrate:

```text
profile or capability pack -> contract -> runtime plan -> local workcell -> evidence -> capsule
```

Governance and capability remain separate rails by ownership, not by semantic kernel. The change
adds bounded projections over existing surfaces and does not create a new execution authority.

## Phase Route

P0 refreshed repository facts, worktree posture, OpenSpec state, and the execution capsule.

P1 adds `design-prep-deferred-packs`, a read-only ledger that groups post-LTS design-prep slices
into future packs with prerequisites. It never deletes, mutates, or promotes the retained
design-prep worktree.

P2 and P7 extend mutation preflight with a `promotion_contract`. The contract can report synthetic
readiness when all gates are supplied, but it still records `mutation_execution_current_lts=false`.

P3 and P8 add runtime-plan registry and composition graph projections to capability pack contracts.
Readiness capsules carry compact refs instead of expanding complete manifests.

P4 proves the quant data-platform capability through explicit local filesystem observe/advise advice
refs and evidence, while target data engines remain unsupported current-LTS behavior.

P5 and P9 connect deferred pack and post-LTS backend boundary refs into execution/readiness
capsules.

P6 bounds coordination history through archive refs and deep-context commands.

P10 refreshes OpenSpec and documentation evidence, then closes the task through archive, closeout,
and strict push.

## Evidence Boundary

Documentation claims are backed by current code surfaces:

- `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/design_prep/deferred_packs.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/coordination_status.py`
- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/mutation/preflight.py
  ```

- Path:

  ```text
  packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/capability_packs.py
  ```

- `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py`

The canonical documentation anchors remain `system/tao.md`,
`docs/operations/blueprint/bp-033-dual-rail-architecture-and-roadmap.md`, and the live OpenSpec
specs under `openspec/specs/`.

## Non-Authority Boundary

All added projections are read-only except existing local filesystem transition runs invoked by
tests. They do not execute providers, persist provider state, mutate repositories, delete
design-prep material, perform rollback, activate post-LTS backends, or change the py36+ LTS floor.
