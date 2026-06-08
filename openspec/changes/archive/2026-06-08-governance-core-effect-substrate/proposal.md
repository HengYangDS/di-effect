# Proposal: Governance Core Effect Substrate

---

## Why

The repository already has core `Effect`, `PolicyContext`, `Clock`, and `EventBus` primitives. The
governance runtime should consume those primitives directly instead of growing another local
execution dialect. The first step is a small, testable substrate that evaluates policy rules through
core `Effect` and injects time, event publication, and evidence publication as capabilities.

---

## What Changes

In scope:

- Add a governance effect-substrate package under the repo policy runtime.
- Add `GovernanceRuntimeEnv` with injected core clock, event bus, and evidence sink capabilities.
- Add a governance policy effect program that evaluates `PolicyRule` rows with core
  `PolicyContext`, publishes a core event envelope, and records an evidence payload.
- Add focused tests for success, event-bus failure, and evidence-sink failure.

Out of scope:

- No rewrite of every existing policy check.
- No new event bus implementation.
- No new clock implementation.
- No durable evidence store activation.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=governance-core-effect-substrate; reuse=extend; change=add a
  repo-policy runtime substrate that executes governance policy programs through core Effect,
  PolicyContext, Clock, EventBus, and injected evidence capabilities;
  facet:lifecycle=runtime,validation;
  facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/effect_substrate/
    tests/unit/di_effect_tooling/repo/policy/runtime/effect_substrate/
    ```

- Interfaces, migrations, or operational risks:

  - This is an additive substrate. Existing policy runtime call sites continue to work.
  - Future checks can migrate one at a time by building `GovernanceRuntimeEnv` at their boundary.
  - Event and evidence publication failures return core `Result.failure` instead of raising hidden
    side effects.
