# Proposal: Align Promotion Readiness Strict Scope

---

## Why

Strict push caught Markdown format drift after promotion-readiness had already recorded a fresh
passing proof. The readiness gate used a cached Markdown check while strict push ran the uncached
full-policy gate, so stale local cache could hide publication blockers.

The execution capsule also reported `strict_push_ready=true` while the raw promotion payload still
showed `promotion_ready=false`, which made the actionable state harder to read.

## What Changes

In scope:

- Align promotion-readiness Markdown format checks with strict-push behavior by removing stale cache
  from the strict Markdown gate.
- Project effective promotion readiness in the execution capsule when a fresh passing proof closes
  the only fail-closed "checks not run" blocker.
- Add focused tests for both projections.

Out of scope:

- Changing strict-push hook order.
- Auto-generating local evidence sinks inside read-only readiness checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=repo.autonomy.promotion_readiness; reuse=extend;
  change=promotion-readiness strict gates must use strict-push-equivalent Markdown format checks and
  expose effective fresh-proof readiness separately from raw fail-closed payload status;
  facet:lifecycle=validation; facet:surface=schema

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness_gates.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_promotion_readiness.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `openspec/specs/proof-lane-execution/spec.md`
