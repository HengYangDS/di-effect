# Proposal: harness-proof-ref-anchor-validation

---

## Why

The harness doctor now validates anchors in external analogue projection refs, but other harness map
evidence refs still only prove that the target path exists. A stale Markdown anchor in `proof_refs`
or `covered_by` can therefore survive while appearing as precise local evidence.

This change extends the same local evidence discipline to harness map proof and coverage refs. It
keeps JSON map-field fragments valid when they point at known top-level fields in the harness map,
while requiring Markdown fragments to resolve to headings.

## What Changes

In scope:

- Add failing tests for stale Markdown anchors in `covered_by`, `proof_refs`, and residue proof
  refs.
- Share a local harness artifact-ref validator across external refs, row-content refs, and residue
  refs.
- Validate `docs/_meta/agent_harness_surface_map.json#field` fragments against harness map fields.

Out of scope:

- Validating every repository proof ref outside the agent harness map.
- Fetching remote references.
- Requiring anchors on refs that intentionally cite a whole artifact.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-proof-ref-anchor-validation; reuse=extend;
  change=harness proof and coverage refs with local fragments must resolve locally;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/artifact_refs.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/row_content.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/agent-surface-contracts/spec.md
    ```
