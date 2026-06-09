# Proposal: Post-LTS Target Topology Boundary

---

## Why

The Python 3.12 epoch is active and the extraction queue is closed, so the global capsule now needs
a concrete post-LTS continuation that is more useful than another epoch-switch prompt. The next
surface must preserve the user's requested fast convergence while staying faithful to repository
truth: the quant target architecture exists as a contract, but Rust hot-path runtime, provider
execution, and target backend execution are not active capabilities yet.

This change makes that boundary machine-readable. Agents can see the selected target topology,
required role membranes and deletion tests, remaining blockers, and proof refs without inferring
runtime support from planning text.

---

## What Changes

In scope:

- Add a read-only post-LTS target topology boundary payload for the selected quant platform target.
- Project that payload into the global execution capsule and next action after Python 3.12
  activation.
- Record focused tests proving that Rust/provider/target backend execution remain unsupported.

Out of scope:

- Implementing Rust hot-path execution, provider execution, target backend execution, or network IO.
- Reopening Python runtime-floor compatibility or adding compatibility wrappers.
- Deleting the archived extraction evidence worktree.

---

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `runtime-readiness`: subject=post-lts-target-topology-boundary; reuse=extend; change=add a
  fail-closed readiness payload for post-LTS topology activation; facet:support_status=target-design
- `data-platform`: subject=quant-target-topology-contract; reuse=extend; change=expose selected role
  membrane, deletion-test, and unsupported-execution claims as target evidence;
  facet:domain=quant-data-platform
- `agent-surface-contracts`: subject=global-capsule-post-lts-continuation; reuse=extend;
  change=project post-LTS target topology boundary status and blockers into the execution capsule;
  facet:agent_surface=execution-capsule

---

## Impact

- Affected code/tests:

  - `packages/di-effect-data/src/di_effect_data/platform/target_topology_boundary.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/post_lts/target_topology.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_data/platform/test_target_topology_boundary.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`

- Interfaces, migrations, or operational risks:

  - The execution capsule gains a bounded `post_lts_target_topology` object.
  - The next action remains autocontinue-safe because it is read-only and fail-closed.
  - Agents must not treat the target contract as active Rust/provider/backend execution.
