# Proposal: Strict Vale Fast Config Convergence

## Why

The strict CI lane still invoked `strict-vale-changed` through `.pre-commit-fast.yaml`, where the
hook retained the old display name and accepted pre-commit filename batches. The full-lane config
had
the intended single-invocation contract, but the command-plane default used by `di-effect repo
pre-commit run` made the fast config the effective strict gate source.

## What Changes

- Make `.pre-commit-fast.yaml` use the same `strict-vale-changed` contract as
  `.pre-commit-config.yaml`.
- Extend the config-policy regression test so full and fast pre-commit lanes are both checked.
- Update the proof-lane execution spec so the invariant names both pre-commit config files.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-vale-precommit-batching; reuse=extend; change=strict Vale
  pre-commit execution must keep full and fast pre-commit configs on one canonical strict-audit
  invocation so command-plane defaults cannot reintroduce pre-commit file batching;
  facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No relaxed Vale rules.
- No skipped strict audit lane.
- No new pre-commit wrapper or alias surface.

## Impact

- Strict CI uses one Vale strict-audit invocation for the fast config that the repository CLI
  selects
  by default.
- The full config and fast config have a shared regression test for the hook fields that define the
  batching boundary.
