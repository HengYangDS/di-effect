# Proposal: Remote CI Created Age Evidence

---

## Why

Remote GitLab pipelines can stay in `created` without entering runner queue. The retained evidence
contract already says stuck remote `created` states should route to
`di-effect-ci-runtime-parity-diagnosis`, but the parser currently requires manual boolean flags or
precomputed age seconds. That leaves a discovery gap when an observer records concrete provider
timestamps instead of calculating duration by hand.

This change keeps the existing skill owner and evidence file. It makes the scanner derive stuck age
from timestamp fields so the residual can be discovered from durable facts rather than chat memory.

---

## What Changes

In scope:

- Derive remote CI stuck age from `created_at` plus `observed_at`/`checked_at`/`detected_at` fields.
- Treat a `created` or `waiting_for_resource` status as unresolved when the derived age meets the
  existing scheduler residual threshold.
- Preserve the derived age in source detail when explicit `age_seconds` is absent.
- Add focused tests for timestamp-derived created-state evidence.

Out of scope:

- Changing the threshold.
- Treating a newly-created pipeline with no age or timestamp evidence as stuck.
- Adding a new skill, registry, or evidence file.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-scheduler-evidence; reuse=extend; change=remote CI
  created-state evidence may derive stuck age from provider timestamps before routing to the
  existing CI runtime parity skill; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/remote_ci.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Evidence rows that include both creation and observation timestamps can now open a live
    `di-effect-ci-runtime-parity-diagnosis` opportunity without duplicating `age_seconds`.
