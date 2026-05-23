# Proposal: Harden Policy Preflight Cache Match Diagnostics

---

## Why

Hosted policy cache summaries can now prove that restored cache files and canonical fingerprints
match current repo inputs, while policy preflight may still report a cache miss. The runtime
diagnostic does not yet expose whether the miss came from command payload resolution, cache path
resolution, missing keys, fingerprint mismatch, or output mismatch.

The repository needs one bounded preflight diagnostic at the shared cache-binding layer so future
hosted runs can distinguish cache-payload problems from cache-predicate problems without adding
check-specific probes.

## What Changes

In scope:

- Emit payload diagnostics when entrypoint-bound preflight probes cannot match the step command.
- Emit cache match diagnostics from the shared bound-cache predicate with path, entry count, key,
  cached/current fingerprint, output status, and reason.
- Add focused tests for both diagnostic paths.

Out of scope:

- Changing cache keys, fingerprints, or hit predicates.
- Making diagnostics mandatory when `DI_EFFECT_POLICY_CACHE_DIAGNOSTICS` is disabled.
- Replacing hosted runner cache storage.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=policy-preflight-cache-match-diagnostics; reuse=extend;
  change=policy preflight cache diagnostics expose payload and bound-cache match details when cache
  diagnostics are enabled; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/cache_hits/core.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/cache_hits/entrypoints.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/runtime/test_preflight_cache.py`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Preflight diagnostics gain additional bounded lines only when diagnostics are already enabled.
  - Cache behavior is unchanged.
