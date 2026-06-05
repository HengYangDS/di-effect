# Proposal: Governance Runtime Clock Records

---

## Why

The governance planning kernel now receives core `Clock` and `EventBus` capabilities. The runtime
envelope that wraps plans into transition run, evidence, and Chronicle candidate records still has a
gap: those records do not carry an injected runtime timestamp. That makes replay and audit records
less deterministic than the planning effect itself.

This change keeps the design narrow. It does not add more lifecycle events or new transport
entities. It uses the existing injected `Clock` capability to stamp runtime records at the boundary
where runtime records are built.

## What Changes

In scope:

- Use `GovernanceEffectEnv.clock.utc_now()` when `GovernanceTransitionRuntime.run_intent()` builds
  the runtime outcome.
- Store the same timestamp in `TransitionRun.started_at`, `TransitionRun.finished_at`, runtime
  metadata, evidence metadata, and the Chronicle candidate payload.
- Return a typed `GovernanceError` through `Result.failure` if the injected clock fails.
- Add a deterministic clock test for runtime records.

Out of scope:

- No new runtime lifecycle events.
- No new event bus implementation.
- No Chronicle writer or evidence publisher behavior change.
- No bulk migration of other raw time call sites.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=governance-runtime-clock-records; reuse=extend; change=make
  governance runtime outcome records use the injected core Clock for deterministic run, evidence,
  and Chronicle-candidate timestamps; facet:lifecycle=authoring,validation,runtime;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-governance/src/di_effect_governance/kernel/runtime.py
  tests/unit/di_effect_governance/test_kernel_runtime_plans.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - Existing `GovernanceTransitionRuntime` API stays unchanged.
  - Outcome payloads gain deterministic runtime timestamp fields.
  - Adapter invocation semantics do not change.
