# Proposal: Pipeline Spec Feature Store Registry Fix

---

## Why

Protected branch pre-push failed in the changed-test gate because the pipeline spec builder registry
still pointed at the retired feature-store support package path:
`examples.data_platform.feature_store.workflow.pipeline`.

The feature-store example now keeps implementation support packages private under underscore
packages, so the canonical builder lives at
`examples.data_platform.feature_store._workflow.pipeline.build_feature_store_spec`.

## What Changes

- Update `.config/tooling/repo/pipeline_specs.toml` so `stage5_feature_store_spec` points at the
  current feature-store builder module.
- Archive the repair under the existing pipeline spec builder importability contract.

## Non-Goals

- No changes to the feature-store pipeline implementation.
- No compatibility alias for the retired non-private `workflow` package path.
- No weakening of the pipeline spec policy test.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=feature-store-pipeline-spec-registry; reuse=extend; change=the
  feature-store pipeline spec builder registry follows the private support package path and remains
  importable before protected branch publication; facet:lifecycle=validation; facet:surface=schema;
  facet:authority=repo-local

## Impact

- `.config/tooling/repo/pipeline_specs.toml`
- `openspec/specs/proof-lane-execution/spec.md`
