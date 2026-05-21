# Design: Add Skill Eval Coverage Governance

---

## Context

The current eval runner answers whether present contracts are structurally usable. The missing
question is which skills should receive eval contracts next. A manual-only answer does not scale:
new high-impact skills can enter the portfolio without any machine-visible coverage signal.

---

## Decisions

- Keep coverage classification in `skill_eval_coverage.py` so report construction, contract shape
  validation, and coverage policy remain separate modules.
- Use activation contracts as the authority for high-impact scope. A tracked skill is recommended
  for eval coverage when its activation row shows governed path scope, critical activation intent,
  validation blast radius, or coordination/guard broadcast impact.
- Treat explicit behavior-proof language in `SKILL.md` as mandatory eval coverage.
- Emit required coverage as failing findings and recommended coverage as warning findings.
- Keep `--fail-on-findings` based on failing findings only, so recommended backlog rows do not block
  normal closeout.

---

## Alternatives Considered

- Require `eval.yaml` for every skill immediately. Rejected because shared small OpenSpec action
  skills can stay inline-only until evidence shows ambiguity.
- Put coverage recommendations into `skill-scan` opportunity rows. Rejected for now because
  `skill-scan` is the structural cleanliness gate; the eval runner is the better home for behavior
  proof coverage posture.
- Hard-code a fixed skill allowlist. Rejected because activation contracts already carry the SSOT
  for scope and impact.

---

## Validation

- Unit tests cover covered skills, static eval failures, and recommended high-impact coverage.
- `di-effect repo opportunity skill-eval --check --fail-on-findings` verifies report freshness while
  allowing warning-only recommendations.
- Existing docs, OpenSpec, layout, import, and command-policy gates cover the integrated change.
