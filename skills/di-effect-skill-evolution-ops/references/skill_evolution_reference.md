# Skill Evolution Reference

## Discovery Signals

`discover_skill_opportunities.py` combines these signal sources:

- `var/tools/agents/events.log`: task/file activity density by domain.
- `var/evidence/**/assumptions.json`: `revisit=true` decisions (friction signal).
- `var/reports/tests/summary.json`: gate failure signal.
- `var/reports/tests/coverage.xml`: coverage gap and hotspot signal.

---

## Scoring Model (Adaptive)

Per-domain score:

- `task_hits * 3`
- `revisit_hits * 6`
- `gate_failures * 10`
- `int(coverage_gap * 100)`
- `+8` when domain has no mapped existing skill (`action=create`)
- Optional per-domain multiplier from
  `var/artifacts/skills/opportunity_weights.json` (`domain_multipliers`).

Weights are learned weekly by `tune_skill_opportunity_weights.py` from DECP-2 task outcomes:

- Completion rate
- Reopen rate
- Regression rate

Output action:

- `update`: mapped skill exists.
- `create`: mapped skill missing or unmapped domain.

---

## Commands

```bash
# Learn adaptive scoring weights from recent execution outcomes
python -m scripts.maintenance.tune_skill_opportunity_weights

# Run discovery with defaults
python -m scripts.maintenance.discover_skill_opportunities

# Sync ranked opportunities into DECP-2 tasks (create/reopen)
python -m scripts.maintenance.sync_skill_evolution_tasks --apply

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
1. `scripts/maintenance/autonomous_evolve.py` sync phase runs weekly weight tuning first.
1. `scripts/maintenance/autonomous_evolve.py` sync phase already runs discovery.
1. Schedule opportunity->task sync:
1. `scripts/maintenance/autonomous_evolve.py` sync phase runs task sync with `--apply`.
1. Review ranked opportunities:
1. `var/artifacts/skills/opportunities.md`
1. Review generated backlog actions:
1. `var/artifacts/skills/opportunity_tasks.json`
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
