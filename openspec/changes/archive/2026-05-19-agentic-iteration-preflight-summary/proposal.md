# Change: agentic-iteration-preflight-summary

---

## Why

Agents repeatedly lose time on two late-cycle ambiguity classes: local environment setup that is
ready but reports auxiliary drift, and strict-push precursor checks that already passed for the
current HEAD but remain hidden behind a fail-closed capsule summary. The latest promotion-readiness
proof cache closes the evidence gap, but the global execution capsule still requires readers to
infer whether the remaining blocker is only "checks not run in this read-only capsule" or a real
publication blocker.

## What Changes

- Extend `agent-surface-contracts` (subject=agentic-iteration-preflight, reuse=extend,
  change=surface bounded iteration preflight posture in the execution capsule) so the capsule
  distinguishes host-environment readiness, non-blocking auxiliary issues, fresh promotion proof
  readiness, unresolved blockers, and the next strict-push precursor action.
- Keep `repo autonomy execution-capsule` read-only: it may read the latest proof artifact and env
  projection, but it MUST NOT execute proof commands or write artifacts.
- Preserve `repo autonomy promotion-readiness` fail-closed semantics when explicit checks have not
  run; the new view is a derived agent-facing preflight summary, not a second proof authority.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agentic-iteration-preflight; reuse=extend; change=the global
  execution capsule must expose bounded host-env, proof freshness, strict-push readiness, unresolved
  blocker, and next-action posture for agentic iteration; facet:lifecycle=runtime

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - JSON output gains additive `promotion_readiness.host_env` and
    `promotion_readiness.iteration_preflight` fields.
  - Summary output gains one compact `iteration_preflight` line.
  - No runtime mutation, provider execution, or proof execution is introduced.

## Non-Goals

- Making the execution capsule run strict-push checks.
- Treating stale, failed, or mismatched proof artifacts as readiness.
- Adding provider execution, mutation, rollback, or post-LTS target backend support.
