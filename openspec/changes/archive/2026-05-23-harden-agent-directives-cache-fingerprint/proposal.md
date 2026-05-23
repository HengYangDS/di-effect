# Proposal: Harden Agent Directives Cache Fingerprint

---

## Why

The `agent-directives` governance check was cache-enabled, but its fingerprint treated directory
metadata and absolute checkout paths as proof inputs. Python execution can refresh `__pycache__`
directory mtimes, so a clean run could write a cache entry that was stale by the next preflight.

This makes the full cached policy lane slower and less trustworthy: the cache authority is present,
but its input boundary is broader than the governed directive surface.

---

## What Changes

In scope:

- Replace stat-based agent-directive fingerprint inputs with repository-relative content and
  existence tokens.
- Exclude runtime cache directories from directive import-scan fingerprint inputs.
- Add tests proving runtime cache artifacts do not invalidate the fingerprint and identical worktree
  content produces the same fingerprint.

Out of scope:

- Changing the agent-directives policy rules or directive payload schema.
- Introducing a second cache format or a parallel policy-run profile.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=agent-directives-cache-fingerprint; reuse=extend; change=agent-directive
  cache fingerprints become content-based, runtime-artifact-neutral, and worktree-neutral;
  facet:surface=cli

---

## Impact

- Affected code/tests:

  - `di-effect repo check governance agent-directives`
  - `di-effect policy run --mode full --profile full-cached`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/directives/fingerprint.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/test_directives.py`

- Interfaces, migrations, or operational risks:

  - Existing cache entries may miss once because the fingerprint semantics change, then converge to
    stable hits.
