# Proposal: expose-transition-readiness-next-capsule

---

## Why

`di-effect repo transition readiness` now exposes the current dual-rail support map and next
implementation slices. The full readiness JSON is useful for inspection, but long-running agents
need an even smaller continuation card that names the selected next slice, current support boundary,
blocked runtime actions, and validation commands without rereading the whole payload.

---

## What Changes

In scope:

- Add a `--capsule` view to `di-effect repo transition readiness`.
- Allow `--slice <slice-id>` selection for the next implementation slice.
- Emit compact JSON and summary capsule views for agentic continuation.
- Add focused tests for default, capability-filtered, and CLI capsule behavior.

Out of scope:

- Starting or scheduling the selected slice automatically.
- Executing proofs, providers, filesystem adapters, branch operations, or mutations.
- Replacing long-run checkpoints, transition workcells, or coordination status.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-readiness-capsule-runtime; reuse=extend; change=Readiness can emit
  one compact next-slice capsule while preserving the read-only transition runtime boundary;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema
- `agent-surface-contracts`: subject=bounded-readiness-continuation-card; reuse=extend; change=Agent
  continuation can load the next implementation slice from a bounded readiness capsule instead of
  the full readiness payload; facet:lifecycle=runtime,validation; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.transition_packs.readiness.projection`
  - `di_effect_tooling.repo.transition_packs.readiness.cli`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py`

- Interfaces, migrations, or operational risks:

  - Additive CLI flags only.
  - The capsule is derived from the existing readiness payload.
  - Unknown slice selection returns a warning capsule and non-zero CLI status.
