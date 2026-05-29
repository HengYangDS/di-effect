# Proposal: CI Portability Policy Path Closure

---

## Why

Hosted GitLab `python-portability` jobs for Python 3.12, 3.13, and 3.14 failed after the CI surface
layout move. The failing test still built a synthetic policy source at the retired flat path
`.config/ci/cross-platform-portability.toml`, while the canonical policy source now lives at
`.config/ci/policies/cross-platform-portability.toml`.

That mismatch made the portability scanner treat the synthetic policy file as ordinary content and
report a Windows absolute path token that should be allowed inside the policy source itself.

---

## What Changes

In scope:

- Update the focused portability policy test fixture to use the canonical role-based CI policy path.
- Record the hosted portability closure in the existing proof-lane capability.

Out of scope:

- Restoring the retired flat `.config/ci` policy path.
- Adding compatibility aliases or path forwarding.
- Changing the portability scanner's policy-source semantics beyond the stale fixture path.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-python-portability; reuse=extend; change=portability
  policy-source tests and hosted matrix lanes must use the canonical `.config/ci/policies/` path
  after the CI surface layout convergence.

---

## Impact

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/portability/cross_platform/test_policy.py`

- Risks:

  - Low. The code path already derives its allowlist from the canonical policy; the failing fixture
    was the stale surface.
