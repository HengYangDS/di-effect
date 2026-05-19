# Proposal: Mutation Readiness Preflight Gate

---

## Why

The current transition mutation preflight is intentionally fail-closed, but it reports broad
unsupported runtime boundaries instead of a concrete promotion gate. The next governance slice needs
the preflight surface to say exactly which mutation promotion obligations are missing before any
future block, auto, provider, or repository-mutation work can be treated as ready.

This must land as current-LTS projection logic only. It must not execute mutation, provider
backends, rollback, or target data engines.

---

## What Changes

In scope:

- Add a structured fail-closed mutation readiness gate to the existing transition mutation preflight
  projection.
- Report gate-specific blockers for coordination safety, peer worktree cleanliness, rollback
  evidence, proof/evidence availability, allowed target scope, and provider membrane readiness.
- Keep the current command-plane preflight read-only and blocked unless all promotion gates are
  explicitly satisfied.

Out of scope:

- Repository mutation execution, provider execution, provider persistence, block mode, auto mode,
  rollback execution, or target-backend execution.
- New compatibility boundaries, forwarding shells, or alternate mutation workflow owners.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-mutation-preflight-gate; reuse=extend; change=transition mutation
  promotion readiness must fail closed on explicit coordination, rollback, evidence, scope, proof,
  and provider membrane gates; facet:lifecycle=runtime

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/mutation/preflight.py
    ```

  - `tests/unit/di_effect_tooling/repo/transition_packs/test_mutation_preflight.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`
  - `openspec/specs/kernel/spec.md`

- Interfaces, migrations, or operational risks:

  - The `di-effect repo transition mutation-preflight` payload gains structured gate fields while
    retaining the existing blocked-by-default posture.
  - Current LTS users remain on observe/advise/local proof closure; no mutation-ready runtime is
    claimed by this change.
