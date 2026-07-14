# Proposal: Type Transition Profile Tests

---

## Why

The transition profile-flow tests now cover workcell and capsule observe/advise ref projection.
Focused runtime tests pass, but explicitly targeting those test modules with the repository `ty`
quality command exposed avoidable typing noise from generic `object` fixtures and nested JSON
payloads.

That noise weakens the proof lane because future real diagnostics can hide in known test typing
debt. The fix is test-only: keep the same assertions and runtime behavior while giving the checker
enough structure to validate the proof tests directly.

---

## What Changes

In scope:

- Add typed pytest capture fixtures for transition profile-flow CLI tests.
- Add local JSON payload narrowing helpers for nested mapping assertions.
- Keep fixture payload generation compatible with the JSON test writer contract.
- Verify the touched tests pass under pytest, Ruff, mypy, ty, and runtime-floor compatibility
  checks.

Out of scope:

- Runtime behavior changes.
- Workcell or capsule schema changes.
- Broader test-suite typing cleanup outside the touched transition proof tests.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=transition-profile-flow-tests; reuse=extend; change=transition
  profile-flow proof tests that are explicitly targeted by quality tooling MUST remain
  type-checkable without known diagnostics; facet:surface=tests; facet:proof=typing

---

## Impact

- Affected tests:

  - `tests/unit/di_effect_contracts/test_transition_runtime_contracts.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`

- Risk:

  - Test-only typing changes.
  - No production imports, runtime paths, or payload schemas are changed.
