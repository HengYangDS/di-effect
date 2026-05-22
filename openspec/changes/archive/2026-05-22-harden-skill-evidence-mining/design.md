# Design: Harden Skill Evidence Mining

---

## Decision

Extend the existing `skill_evidence.py` marker tables instead of adding a second scanner or a
language-specific taxonomy. Chinese and English evidence both map into the same candidate rows:
`evidence_new_skill`, `evidence_contract_gap`, and `evidence_meta_skill`.

---

## Rationale

The scanner is the deterministic self-evolution front door. A second evidence scanner or
language-specific output category would split authority and make downstream opportunity reports
harder to compare over time.

The stable taxonomy remains:

- `compose`
- `evaluate`
- `lifecycle`
- `represent`
- `safety`

Chinese evidence expands marker recognition only. It does not change scoring, source thresholds,
contract matching, or the rule that a new skill still requires human validation.

---

## Validation

- Focused unit tests cover Chinese unknown-skill markers and Chinese meta-skill signals.
- `skill-scan` and `skill-proof` remain artifact-clean.
- Fast policy validates Python, Markdown, command literals, and OpenSpec delta coverage.
