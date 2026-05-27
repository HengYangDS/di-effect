# Proposal: Skill Policy Cache-Hit Overhead Evidence

---

## Why

Skill opportunity discovery already turns hook timing budget overruns into evaluative portfolio
evidence and enriches them with matching full-policy timing context. The current detail preserves
wall time, cache mix, executed count, and slow executed steps, but it drops slow cache-hit steps
even though the policy timing telemetry already records them.

That hides an important first-principles distinction: a cache hit can still be expensive if
fingerprint or preflight probes spend seconds before returning cached results. Treating that as
"cached, therefore optimized" weakens the evolution loop and can send follow-up work toward new
skills or budget changes instead of the actual timing mechanism.

---

## What Changes

In scope:

- Preserve bounded `slowest_cached` policy timing detail when hook timing evidence matches a
  full-policy timing row.
- Document that slow cache-hit probe cost is diagnostic overhead evidence, not a new skill or budget
  exception.
- Add focused unit coverage proving the emitted opportunity detail includes bounded cache-hit
  overhead labels and durations.

Out of scope:

- Adding a new skill, storage backend, dependency, registry, or proof ledger.
- Changing policy budgets or cache behavior.
- Replacing JSONL evidence streams or adding a query projection.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=hook timing
  policy context preserves bounded slow cache-hit overhead detail; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `di-effect repo opportunity skill-scan`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/hook_timing.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_hook_timing_evidence.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI option changes.
  - No tracked format migration.
  - Existing clean portfolios remain clean; only source-detail text becomes more diagnostic when
    matching policy timing rows contain `slowest_cached`.
