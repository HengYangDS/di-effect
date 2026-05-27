# Design: Surface Stale Skill Proof Projections

---

## Decision

Reuse the existing `skill-scan` opportunity report and artifact projection comparator. When the
local proof report files already exist, `skill-scan` computes the current proof report in memory and
compares it with the local JSON and Markdown projections. Any mismatch becomes one
`di-effect-skill-portfolio-governance` opportunity.

---

## Rationale

- `var/artifacts/skills/proof_report.*` is a derived view, not owner truth.
- Missing ignored projections are normal on fresh checkouts and should not fail discovery.
- Existing stale projections are actionable because they can mislead agents that read compact
  reports before running proof checks.
- A portfolio opportunity is enough: the repair command is already
  `di-effect repo opportunity skill-proof`.

---

## Alternatives Rejected

- **Track proof reports in git**: rejected because projections are disposable local views.
- **Create a new artifact freshness command**: rejected because `skill-scan` already owns skill
  opportunity discovery.
- **Change proof storage format**: rejected because the problem is projection freshness, not proof
  ledger expressiveness.
