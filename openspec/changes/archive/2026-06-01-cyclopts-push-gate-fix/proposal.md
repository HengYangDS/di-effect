# Proposal: cyclopts-push-gate-fix

## Why

The Cyclopts leaf pilot passed its focused and full policy gates, but the post-closeout pre-push
changed-tests slice found two missed compatibility edges:

- the pydoclint wrapper tests still asserted the old direct `pydoclint.main` subprocess module;
- the parser compatibility runner only added missing yield properties, so an existing but
  incompatible `many_yields` property could escape the adapter.

The third failure was environmental: the primary worktree's local runtime had not yet synced the new
Cyclopts dependency. That needs a local environment refresh before publication, but the code and
tests should also prove the compatibility boundary explicitly.

## What Changes

- Make the pydoclint compatibility runner verify whether an existing `many_yields` property actually
  projects generator returns, replacing it when it is incompatible.
- Update pydoclint wrapper tests to assert the repo-owned runner subprocess module.
- Add a regression test for pre-existing incompatible yield properties.
- Keep the Cyclopts pilot scope unchanged: `repo.branch.promotion-policy` remains the only active
  Cyclopts leaf.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-runtime-boundary; reuse=extend; change=the Cyclopts
  pilot's Python quality compatibility proof now covers incompatible pre-existing parser yield
  properties and the repo-owned pydoclint subprocess entrypoint.

## Impact

- No new public CLI commands.
- No new framework authority or dependency policy.
- Publication still requires syncing the primary local runtime with the dependency lock before
  pre-push changed-tests run.
