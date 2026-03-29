# Skill Evolution Reference

---

## Discovery Signals

`discover_skill_opportunities.py` combines these signal sources:

- `var/tools/agents/events.log`: task/file activity density by domain.
- `var/tools/agents/events.log` event text (`title/goal/reason/...`): semantic domain inference for
  no-file events and `domain=...` hints.

- `var/tools/agents/events.log` blocked statuses: explicit friction escalation (`blocked_hits`).
- Cross-domain ambiguity events: conflict tracking (`conflict_hits`) and score penalties to suppress
  noisy multi-domain over-attribution.

- Unmapped event paths: dynamic-domain inference with minimum-hit guard to avoid one-off noise.
- `var/evidence/**/assumptions.json`: `revisit=true` decisions (friction signal).
- `var/reports/tests/summary.json`: gate failure signal.
- `var/reports/tests/coverage.xml`: coverage gap and hotspot signal.
- `var/artifacts/skills/opportunity_tasks.json` (+ history): sync execution pressure/noise
  (`failed`, promotion/reopen/canary/max-action skips) for automation-friction aware ranking.

- `var/evidence/*/skill-opportunity-causality.json`: weight/ranking causality feedback
  (`relation=diverged|aligned`, non-stable ranking deltas) for divergence-aware escalation.

---

## Scoring Model (Adaptive)

Per-domain score:

- `task_hits * 3`
- `revisit_hits * 6`
- `gate_failures * 10`
- `int(coverage_gap * 100)`
- `sync_pressure_weight * (sync_pressure_hits + 2 * sync_failed_hits)` with low-signal sync noise
  penalty

- `causality_divergence_weight * causality_diverged_hits` plus causality shift/alignment modifiers
- `+8` when domain has no mapped existing skill (`action=create`)
- Optional per-domain multiplier from
  `var/artifacts/skills/opportunity_weights.json` (`domain_multipliers`).

Opportunity metadata (for unattended scheduling):

- `confidence`: evidence reliability from multi-source signal density.
- `novelty`: exploration value for new/dynamic domains.
- `expected_roi`: estimated payoff from completion/reopen history + friction penalties.
- `priority_score`: blended scheduling score used for automation ordering.
- `stability_runs`: consecutive appearances of the same opportunity id.
- `promotion_ready`: gating flag for unattended `create` actions (prevents one-shot noise).
- `novelty_decay`: cross-run novelty attenuation for persistent flat/down opportunities.

Adaptive discovery weighting:

- Discovery consumes historical skill-task sync reports (`opportunity_tasks.json` and history) to
  learn per-domain adaptive multipliers (bounded drift, evidence minimum sample guard).

- Domains with repeated successful create/reopen outcomes are moderately boosted.
- Domains with repeated low-signal skips/failed outcomes are moderately damped.
- Discovery also fuses direct per-domain sync pressure/noise counts and causality divergence/alignment
  counts into domain signals before ranking.

Weights are learned weekly by `tune_skill_opportunity_weights.py` from control-plane task outcomes:

- Completion rate
- Reopen rate
- Regression rate
- Sync execution feedback (`opportunity_tasks.json` + history), including
  success/failure actions and low-signal skip diagnostics.

- Causality feedback (`var/evidence/*/skill-opportunity-causality.json`), including divergence/
  alignment and ranking-shift patterns for drift-aware tuning.

Tuner policy presets:

- `interactive`: higher target + faster step updates for manual short feedback loops.
- `supervised`: balanced target and sample threshold for human-reviewed weekly cadence.
- `unattended`: conservative drift for autonomous daily loops (default).

Drift guard:

- Global integer weights are capped per run (`max_global_delta`).
- Domain multipliers are capped per run (`max_domain_delta`).
- Missing domain multipliers decay back to `1.0` gradually instead of dropping abruptly.
- Sync feedback is merged conservatively (sample-gated + drift-capped), so unattended loops do not
  overreact to one-off runs.

- Causality feedback is merged conservatively (sample-gated + drift-capped), so divergence/shift
  anomalies influence weights without destabilizing the loop.

Sync policy tuning (`tune_skill_sync_policy.py`):

- Learns unattended sync thresholds (`min_priority_score`, `min_confidence`, `min_expected_roi`)
  from historical task lifecycle outcomes.

- Optimizes thresholds against selected success, positive recall, and projected opportunity volume.
- Applies drift guard caps (`max_priority_delta`, `max_confidence_delta`, `max_roi_delta`) to
  prevent abrupt threshold swings.

- Produces `var/artifacts/skills/opportunity_sync_policy.json` for downstream task sync defaults.

Output action:

- `update`: mapped skill exists.
- `create`: mapped skill missing or unmapped domain.

---

## Commands

```bash
# Learn adaptive scoring weights from recent execution outcomes
python -m scripts.maintenance.tune_skill_opportunity_weights

# Learn with explicit policy profile (recommended for unattended automation)
python -m scripts.maintenance.tune_skill_opportunity_weights --profile unattended

# Force more aggressive supervised tuning overrides
python -m scripts.maintenance.tune_skill_opportunity_weights \
  --profile supervised \
  --target-completion 0.76 \
  --max-global-delta 2 \
  --max-domain-delta 0.10

# Run discovery with defaults
python -m scripts.maintenance.discover_skill_opportunities

# Learn unattended sync thresholds from outcomes
python -m scripts.maintenance.tune_skill_sync_policy --profile unattended

# Validate command signatures before unattended apply
python -m scripts.maintenance.sync_skill_evolution_tasks --help

# Sync ranked opportunities into control-plane tasks (create/reopen)
python -m scripts.maintenance.sync_skill_evolution_tasks \
  --work-provider control_plane \
  --apply

# Sync with unattended risk filters
python -m scripts.maintenance.sync_skill_evolution_tasks --apply \
  --work-provider control_plane \
  --min-priority-score 20 \
  --min-confidence 0.45 \
  --min-expected-roi 0.25

# Sync with learned policy defaults + canary rollout
python -m scripts.maintenance.sync_skill_evolution_tasks --apply \
  --work-provider control_plane \
  --policy-json var/artifacts/skills/opportunity_sync_policy.json \
  --apply-mode canary \
  --canary-create-limit 1

# Wider telemetry window
python -m scripts.maintenance.discover_skill_opportunities --window-days 30 --top 20

# Custom coverage target and output paths
python -m scripts.maintenance.discover_skill_opportunities \
  --target-coverage 0.97 \
  --output-json var/artifacts/skills/opportunities.json \
  --output-markdown var/artifacts/skills/opportunities.md
```

---

## Continuous Evolution Loop

1. Schedule discovery in unattended workflow:
1. [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py) sync phase runs weight tuning first with
   profile-aware mapping (`daily->unattended`, `weekly->supervised`, `full->interactive`).

1. [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py) sync phase already runs discovery.
1. [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py) sync phase runs sync-policy tuning before task sync.
1. Schedule opportunity->task sync:
1. [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py) sync phase runs task sync with
   `--policy-json ... --apply-mode canary` (profile aware).

1. Review ranked opportunities:
1. `var/artifacts/skills/opportunities.md`
1. Review generated backlog actions:
1. `var/artifacts/skills/opportunity_tasks.json`
1. Review skip diagnostics:
1. `opportunity_tasks.json -> planning.skip_reasons` and `planning.skipped`.
1. Review autonomous causality summary when running unattended:
1. `var/evidence/<tag>/skill-opportunity-causality.json` (weight deltas vs ranking deltas).
1. Inspect `divergence_alerts` and `auto_denoise_recommendations` for persistent unstable domains.
1. Execute top N items:
1. Update existing skill or scaffold a new one.
1. Validate changed skills:
1. `quick_validate.py <skill_path>`
1. Re-run discovery and compare trends:
1. Use `var/artifacts/skills/history/` snapshots.

---

## Guardrails

- Keep skill frontmatter description trigger-focused.
- Require command examples to match real CLI `--help`.
- Validate each touched skill before closure.
- Track persistent opportunities over multiple cycles before major restructuring.
