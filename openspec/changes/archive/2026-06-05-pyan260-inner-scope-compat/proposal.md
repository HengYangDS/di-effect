# Proposal: Pyan 2.6 Inner Scope Compatibility

---

## Why

Hosted `architecture` CI now installs the locked `pyan3==2.6.0`. That release records the current
inner-scope namespace on `ExecuteInInnerScope.inner_ns` and reads it again during `__exit__`.

The repo-owned pyan adapter replaces `__enter__` to tolerate Python 3.12 scope shapes, but it did
not preserve the new `inner_ns` side effect. As a result, hosted architecture graph generation fails
after the dependency refresh even though local older pyan installations can still pass.

---

## What Changes

In scope:

- Preserve `inner_ns` when the repo-owned pyan inner-scope compatibility patch enters a known scope.
- Add focused regression coverage for the pyan 2.6 `__exit__` contract.

Out of scope:

- Replacing pyan, changing architecture graph outputs, or downgrading the dependency refresh.
- Broad changes to architecture graph orchestration.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `architecture-modeling`: subject=pyan-inner-scope-compatibility; reuse=extend; change=preserve
  third-party pyan inner-scope side effects required by supported analyzer releases during
  architecture graph generation; facet:surface=architecture-graphs

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/pyan.py`
  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_pyan.py`

- Interfaces, migrations, or operational risks:

  - No public CLI change; the adapter restores hosted CI compatibility for the locked pyan release.
