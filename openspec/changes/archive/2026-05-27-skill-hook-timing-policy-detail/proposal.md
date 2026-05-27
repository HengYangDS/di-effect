# Proposal: Skill Hook Timing Policy Detail

---

## Why

`skill-scan` correctly turns a latest hook timing budget overrun into a live skill-evaluation
opportunity, but the current source detail stops at the top-level hook budget string. Follow-up work
then has to manually inspect policy timing JSONL or policy logs to identify whether the residual is
cache posture, slow step concentration, or runner/runtime behavior.

The smallest Tao-aligned repair is to keep the existing hook timing fact stream and opportunity
owner, but enrich the same source detail with the matching policy timing summary when available.
That gives the self-evolution loop enough concrete evidence to choose the next owner and proof path
without adding a new skill, datastore, parser API, or registry.

## What Changes

In scope:

- Preserve hook timing budget residual behavior and closure semantics.
- Add compact matching policy timing context to hook timing source details.
- Keep policy timing reads row/byte bounded through existing JSONL helpers.
- Add focused skill-opportunity evidence tests and OpenSpec coverage.

Out of scope:

- Raising hook timing budgets.
- Replacing JSONL storage, adding `orjson`, or adding a query database.
- Creating a new skill for policy performance.
- Reworking policy step execution or cache strategy in this slice.
- Changing remote CI scheduler or runner diagnostics.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-hook-timing-evidence; reuse=extend; change=hook timing
  skill opportunity evidence preserves matching policy timing context so live self-evolution
  residuals are actionable without manual large-log inspection; facet:surface=skills

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/hook_timing.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_hook_timing_evidence.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No command-line interface change.
  - Opportunity artifact text may gain compact source detail when a hook timing overrun matches
    retained policy timing evidence.
