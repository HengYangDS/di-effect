# Proposal: Promote Post-LTS Target Capability Proposals

---

## Why

The archived extraction evidence worktree still carries post-LTS target architecture proposals as branch
local OpenSpec seeds. The Python 3.12 epoch is ready, so the repository should absorb those seeds as
tracked contracts and proof mechanisms instead of keeping them as long-context extraction corpus material.

This change promotes the target capability proposal pack without bulk-merging extraction corpus state. It
lands executable structure for the selected quant platform target and the changed-scope proof graph
pilot, then closes the branch-local extraction corpus paths as absorbed evidence.

## What Changes

In scope:

- Add a structured Python 3.12+ quant platform target architecture contract selecting DolphinDB,
  SeaTunnel/Zeta, Flink fallback, OpenMetadata governance, and bounded Arrow/Polars/Ray/Dask roles.
- Add a changed-scope proof graph comparison packet that emits SubjectCard, RoleMembrane,
  RuleArtifact, ProofSeed, EvidenceBundle, and AgentCapsule fields.
- Extend live specs for kernel target architecture, data-platform target roles, execution IR
  boundaries, and proof-lane comparison evidence.
- Resolve all retained post-LTS extraction corpus pack paths as absorbed target-pack evidence while
  preserving the archived extraction worktree worktree.

Out of scope:

- Running SeaTunnel, DolphinDB, OpenMetadata, Pants, CEL, CUE, or provider backends as active
  runtime truth.
- Deleting the archived extraction worktree worktree.
- Reintroducing runtime-floor or version-suffixed optional Pydantic compatibility surfaces.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=python-target-architecture; reuse=extend; change=Python 3.12+ target work must
  treat legacy compatibility surfaces as migration residue and require role-algebra placement,
  mechanism-before-instance, and cognitive-economy gates; facet:lifecycle=runtime,validation;
  facet:surface=schema,docs
- `data-platform`: subject=quant-platform-final-target; reuse=extend; change=quant platform target
  architecture must select DolphinDB as primary system of record, SeaTunnel/Zeta as primary ingest,
  Flink as bounded fallback, and explicit Arrow/Polars/Ray/Dask roles; facet:lifecycle=runtime;
  facet:surface=schema,docs
- `ir-governance`: subject=execution-ir-stack; reuse=extend; change=execution artifacts and role
  membranes must remain downstream from semantic IR, with Substrait logical-only and DolphinDB
  native execution artifacts; facet:lifecycle=runtime,validation; facet:surface=schema
- `proof-lane-execution`: subject=repo.policy.changed_scope; reuse=extend; change=changed-scope
  proof graph pilots must compare candidate backend closure against the repo-local baseline and
  block promotion on false negatives; facet:lifecycle=validation,runtime; facet:surface=cli,schema

## Impact

- Affected code/tests:

  - `packages/di-effect-data/src/di_effect_data/platform/target_architecture.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/proof_graph/packet.py
    ```

  - `tests/unit/di_effect_data/platform/test_target_architecture.py`
  - `tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py`
  - `.config/tooling/repo/extraction_resolutions.toml`
  - `openspec/specs/{kernel,data-platform,ir-governance,proof-lane-execution}/spec.md`

- Interfaces, migrations, or operational risks:

  - Target contracts are explicit evidence and planning contracts only.
  - Backend execution remains behind future role membranes and proof lanes.
