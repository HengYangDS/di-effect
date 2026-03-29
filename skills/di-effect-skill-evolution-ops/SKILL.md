---
name: di-effect-skill-evolution-ops
description: Continuously discover, prioritize, and evolve skill opportunities in di-effect from telemetry signals (control-plane events, assumptions, and quality reports). Use when improving the skills portfolio, deciding whether to create/update/retire skills, or setting up autonomous skill evolution loops tied to daily unattended runs.
---

# di-effect Skill Evolution Ops

---

## Overview

Use this skill to run a closed-loop process: detect opportunity signals, rank them with explicit
scoring, and convert top opportunities into concrete skill creation or update actions.

---

## Workflow

1. Discover opportunities from telemetry.
1. Run `python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended`.
1. Run `python -m scripts.maintenance.discover_skill_opportunities`.
1. Run `python -m scripts.maintenance.tune_skill_sync_policy --profile unattended`.
1. Verify command surface before apply runs (`python -m <module> --help`) to avoid stale aliases.
1. Review `var/artifacts/skills/opportunities.json` and `opportunities.md`.
1. Sync top opportunities into control-plane backlog.
1. Run `python -m scripts.maintenance.sync_skill_evolution_tasks --work-provider control_plane`
   `--apply --policy-json var/artifacts/skills/opportunity_sync_policy.json --apply-mode canary`
   `--canary-create-limit 1`.

1. Review `var/artifacts/skills/opportunity_tasks.json`.
1. Classify top items.
1. `action=update`: patch existing skill (`SKILL.md`,
   [`agents/interface.yaml`](agents/interface.yaml), references).

1. `action=create`: scaffold a new skill with `skill-creator` process and add references.
1. Execute evolution changes.
1. Run `quick_validate.py` for touched skills.
1. Run targeted markdown checks for modified skill files.
1. Close the loop.
1. Re-run discovery and confirm score/trend changes (new/up/down/flat).
1. If an opportunity remains persistent, split it into narrower domain skills.

---

## Decision Rules

- Prioritize opportunities with high `revisit_hits`, `gate_failures`, and `coverage_gap`.
- Include event semantic signals (`text_hits`, `blocked_hits`) when files are missing from telemetry.
- Penalize cross-domain conflict signals (`conflict_hits`) to reduce ambiguous/noisy opportunity
  inflation.

- Treat repeated domain signals without mapped skill as `create` candidates.
- For dynamic domains, require repeated evidence across runs before creating a new skill.
- Prioritize by `priority_score` with `confidence` and `expected_roi`, not raw score only.
- Use novelty decay (`novelty_decay`) to avoid persistent flat opportunities crowding new ones.
- Use adaptive domain multipliers learned from sync outcomes to rebalance exploration/exploitation.
- Use learned sync policy thresholds from `opportunity_sync_policy.json` before default static
  thresholds.

- In unattended mode, default to `apply-mode=canary` and cap create actions per run.
- Inspect `planning.skip_reasons` in sync report and feed it back to policy tuning.
- Require `promotion_ready=true` for unattended `action=create` dispatch.
- Do not auto-retire skills in one pass; mark as deprecate candidate and observe one more cycle.
- Keep skill edits small and testable; avoid broad multi-domain monolithic skills.
- Keep weight drift gradual: rely on tuner drift guard (`max_global_delta`, `max_domain_delta`) and
  avoid one-shot large scoring swings.

- Treat sync report diagnostics as first-class learning signal: tuner should ingest
  `opportunity_tasks.json` (+ history) so domain weights react to real execution outcomes and
  low-signal skip patterns.

- In unattended cycles, inspect `skill-opportunity-causality.json` to verify that weight changes
  are causally aligned with subsequent opportunity ranking shifts.

- When `divergence_alerts` persists for a domain, apply denoise first (tighten create bias/thresholds)
  before increasing automated create throughput.

- Incorporate sync execution pressure (`failed` actions, `not_promotion_ready`,
  `not_reopen_eligible`, canary/max-action skips) into opportunity prioritization to avoid hiding
  real automation friction.

- Incorporate causality drift feedback (`relation=diverged`, non-stable ranking deltas) into
  opportunity signals so domains with repeated weight/ranking mismatch are escalated for targeted
  skill updates.

- For local-first control-plane mode, always set `--work-provider control_plane`; do not rely on
  adapter defaults.

---

## References

- Mechanism details and commands:
  [references/skill_evolution_reference.md](references/skill_evolution_reference.md)
