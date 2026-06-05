# Proposal: Pre-push Pipeline Spec Builder Fix

---

## Why

The pre-push changed-test gate failed because `.config/tooling/repo/pipeline_specs.toml` referenced
retired pipeline builder callable names such as `build_multi_sink_poc`, while the canonical example
builders now use `*_spec` entrypoints.

## What Changes

In scope:

- Update the pipeline spec builder registry to point at canonical importable callables.
- Keep the stable report labels unchanged.
- Add proof-lane coverage that registry entries must remain importable.

Out of scope:

- Adding an alias callable.
- Renaming the example module or public workflow command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=pipeline-spec-builder-registry; reuse=extend; change=Pipeline spec
  builder registry entries must point at importable canonical callables; facet:lifecycle=validation;
  facet:surface=schema; facet:authority=repo-local

## Impact

- `.config/tooling/repo/pipeline_specs.toml`
- `openspec/specs/proof-lane-execution/spec.md`
