# Change: agentic-iteration-mechanism-closure

---

## Why

The current-LTS dual rail is landed, but repeated agentic work still spends time interpreting local
setup drift and strict-push readiness from multiple partially overlapping summaries. The execution
capsule can report a fresh proof while the underlying fail-closed promotion payload still says
blocked, and fresh task worktrees often start without ignored local artifact directories.

This change closes that iteration gap by projecting one bounded setup and readiness verdict before
agents decide whether to run proof, repair local sinks, or publish.

## What Changes

- Add a compact local setup posture to promotion-readiness, covering host env, local artifact sinks,
  proof sink, and report root bootstrap commands.
- Add handoff recovery contract generation/checking to the shared promotion-readiness gate graph.
- Add an effective readiness state to the execution capsule so agents can distinguish `not-run`,
  `stale-proof`, `fresh-ready`, and `fresh-blocked` without reading long proof details.
- Extend live specs so taxonomy, agent surface, and proof-lane contracts describe this mechanism as
  current-LTS iteration infrastructure, while OpenSpec version upgrades remain deferred evaluation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agentic-iteration-preflight; reuse=extend; change=execution
  capsule and promotion-readiness summaries must expose effective readiness and setup posture;
  facet:lifecycle=runtime,validation
- `proof-lane-execution`: subject=strict-promotion-gate-graph; reuse=extend; change=promotion
  readiness must include handoff recovery and local proof/report bootstrap posture before strict
  publication; facet:lifecycle=validation,runtime
- `taxonomy-governance`: subject=iteration-mechanism-taxonomy; reuse=extend; change=taxonomy
  coordinates must separate current-LTS iteration mechanisms from deferred OpenSpec upgrade and
  post-LTS backend packs; facet:lifecycle=authoring,validation

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness_gates.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_promotion_readiness.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`

- Interfaces, migrations, or operational risks:

  - Promotion-readiness JSON gains additive `local_setup` posture.
  - Execution capsule JSON gains additive `effective_state` and local setup projection fields.
  - Capsule summary wording changes to avoid treating a fail-closed no-check payload as a failed
    fresh proof.

## Non-Goals

- Upgrading OpenSpec itself.
- Changing current current runtime line support boundaries.
- Executing target backends, provider actions, mutations, or rollback adapters.
