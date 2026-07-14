# Proposal: Pre-Push Target Scope Deletion

---

## Why

Pre-push planning correctly observes every changed path, including deletions, to decide whether a
broader policy or template lane is needed. It then passed that same status-neutral path set to
governance-fact materialization. A deleted `.node-version` therefore entered target-side skill
activation and failed because the current contract intentionally leaves the removed selector
unmatched.

The hook must retain raw push paths for planning while materializing governance facts only from
paths that exist in the target ref.

---

## What Changes

In scope:

- Derive a second pre-push, target-side scope with `--diff-filter=ACMRT` for governance facts.
- Preserve the unfiltered push scope for policy and CI-template planning.
- Fail closed when raw push scope is known but target-side governance scope cannot be derived.
- Add focused hook-runtime regressions and the required proof-lane review-trigger exclusion.

Out of scope:

- Removing deletion awareness from pre-push policy or template planning.
- Reintroducing `.node-version` or changing its activation-contract boundary.
- Bypassing pre-push hooks, policy gates, or submit-branch publication rules.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=prepush-target-side-governance-scope; reuse=extend;
  change=pre-push keeps raw change paths for planning while materializing governance facts only from
  target-side paths; facet:lifecycle=implementation,validation; facet:surface=cli;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.githooks/_pre_push/ci_templates.py`
  - `.githooks/_pre_push/runtime/bootstrap.py`
  - `.githooks/_pre_push/runtime/control.py`
  - `.githooks/_pre_push/runtime/scope.py`
  - `.githooks/_pre_push/runtime/state.py`
  - `tests/unit/di_effect_tooling/repo/test_githook_runtime_helpers.py`
  - `docs/studies/dossiers/agent-harness-surface-map.md`

- Interfaces, migrations, or operational risks:

  - Pre-push governance manifests no longer contain deleted target paths.
  - Broader planning remains conservative because it continues to consume the raw push scope.
