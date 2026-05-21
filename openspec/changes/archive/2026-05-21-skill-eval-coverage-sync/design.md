# Design: Add Skill Eval Coverage Sync

---

## Context

Coverage recommendations are deliberately warning-only in `skill-eval`. That is correct for
closeout, but it leaves a planning gap: high-impact skills without `eval.yaml` are visible in a
report, not in a task projection.

---

## Decisions

- Add a separate `skill_eval/sync.py` projection module inside the cohesive `skill_eval/` namespace
  so the command layer stays thin and the eval report remains the coverage posture SSOT.
- Read `eval_report.json` rather than rescanning skills. This avoids duplicating activation-contract
  classification and keeps `skill-eval` as the only coverage classifier.
- Project only `eval_coverage_required` and `eval_coverage_recommended` findings. Other eval
  findings remain report findings until a separate evidence-backed need exists.
- Write `var/artifacts/skills/eval_tasks.json` instead of extending `opportunity_tasks.json`.
  Structural skill drift and eval coverage backlog have different input authorities.

---

## Alternatives Considered

- Extend `skill-sync` to read both `opportunities.json` and `eval_report.json`. Rejected because the
  command name and artifact would hide two different evidence sources behind one projection surface.
- Put coverage recommendations into `skill-scan`. Rejected because `skill-scan` remains the
  structural cleanliness and evidence mining surface, while coverage posture belongs to
  `skill-eval`.
- Project every eval finding. Rejected for this slice because case-level lint and coverage backlog
  have different severity and closure semantics.

---

## Validation

- Unit tests cover coverage finding projection and command-plane registration.
- Artifact default tests cover the new canonical path.
- Inventory, command registry, OpenSpec, layout, import, policy, and skill checks validate the
  integrated command surface.
