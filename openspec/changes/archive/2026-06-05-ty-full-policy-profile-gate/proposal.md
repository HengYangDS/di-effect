# Proposal: Ty Full Policy Profile Gate

---

## Why

The policy profile data already declares `ty_changed_only`, but the policy runner did not carry that
field through the CLI, changed-scope resolver, or step-builder request. As a result, a full profile
could say full while the `Check ty` step stayed hard-coded to changed-only semantics.

That is the wrong failure stage. A publication/full policy lane must prove full type-checker scope
by construction instead of relying on a late hosted or manual rerun to reveal that `ty` was still
scoped.

## What Changes

In scope:

- Add `DI_EFFECT_POLICY_TY_CHANGED_ONLY` and `--ty-changed-only/--ty-full` to the policy runner.
- Thread `ty_changed_only` through profile defaults, changed-scope resolution, evidence metadata,
  and policy step-builder requests.
- Make `full-cached` and closure profiles keep `ty` full-scope while fast profiles keep it targeted.
- Synchronize runbook, just recipe, generated quality inventory, and focused tests.

Out of scope:

- Changing `ty` checker behavior itself.
- Reworking mypy, CLI, docs, or Mermaid changed-scope semantics beyond the parallel `ty` field.
- Migrating policy runner commands to Cyclopts in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=policy-ty-scope-selection; reuse=extend; change=policy profiles
  must propagate `ty` changed-scope selection so full lanes run full-scope type checking and fast
  lanes remain targeted; facet:surface=schema; facet:lifecycle=validation;
  facet:authority=repo-local

## Impact

- Affected code:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/changes.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/profiles/automation/run_policy.toml`

- Validation:

  - focused policy runner/profile/step-builder tests
  - OpenSpec strict validation and spec-delta checks
  - docs checks for changed runbook/spec markdown
  - changed-scope policy gates
