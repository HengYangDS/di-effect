# Proposal: Python Runtime Authority Strict Audit Fix

---

## Why

Protected branch publication correctly blocked the prior runtime-authority change because the CI
runtime policy checker consumed the Python portability authority through an `Any` parameter. The
runtime behavior was correct, but the checker boundary still violated the repository strict-audit
contract for governance code.

This follow-up keeps the runtime authority mechanism unchanged while making the checker consume that
authority through a typed local protocol.

---

## What Changes

In scope:

- Replace the `Any` runtime-authority helper parameter in the CI runtime policy checker with a
  narrow typed protocol for the fields the checker consumes.
- Prove the fix with strict quality audit, focused CI runtime tests, module-layout checks, and
  changed-scope policy.

Out of scope:

- Changing Python runtime floor/default or portability lanes.
- Changing hosted or local CI YAML surfaces.
- Adding a new Python runtime authority surface.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=ci-runtime-authority-typed-boundary; reuse=extend; change=CI runtime
  policy checks that compose the Python portability authority must keep a strict-audit-clean typed
  boundary instead of broad `Any` authority payloads.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

  - `tests/unit/di_effect_tooling/repo/ci/test_python_runtime_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`

- Interfaces, migrations, or operational risks:

  - No runtime behavior changes.
  - The protected-branch strict audit gate remains the enforcement surface.
