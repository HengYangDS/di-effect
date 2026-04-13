# Proposal: Harden review branch publication guard

## Why

The local-first collaboration model already blocks publishing `task/*`, `integration/*`, and
direct `dev` or `master` updates. One gap remains: operators can still publish remote `submit/*`
refs from arbitrary local branches, and `HEAD:refs/heads/submit/*` can hide the real local branch
role from the pre-push guard.

That weakens the intended branch contract because remote review publication is supposed to come only
from a proven local `submit/*` branch materialized by the tracked export flow.

______________________________________________________________________

## What Changes

In scope:

- resolve `HEAD` to the active local branch before pre-push publication policy checks run
- require remote `submit/*` publication to originate from local `submit/*` branches
- reject repurposing local `submit/*` branches onto non-review remote branch names
- add focused tests and a short operator-facing doc note for the tightened rule

Out of scope:

- changing hosted MR target policy (`submit/* -> dev -> master` remains unchanged)
- changing break-glass override semantics for restricted branch publication
- changing local task replay, submit export, or retirement mechanics

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=pre-push branch publication MUST resolve `HEAD` to the
  active local branch and MUST allow remote `submit/*` publication only from local `submit/*`
  branches so reviewed collaboration stays aligned with the local-first proof flow

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.githooks/pre-push`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `docs/onboarding/contributing.md`

- Interfaces, migrations, or operational risks:

  - low risk; the change only closes review-branch publication bypasses and keeps break-glass
    override behavior unchanged
