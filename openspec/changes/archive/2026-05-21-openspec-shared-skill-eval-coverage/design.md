# Design: Add Eval Coverage For Shared OpenSpec Skills

---

## Context

The shared OpenSpec skills are small and inline-only, but they form a lifecycle chain: explore,
propose, apply, archive. Without eval contracts, their adjacent trigger boundaries are documented
only in prose.

---

## Decisions

- Add contracts without changing `SKILL.md` bodies. The current prose is clear; the missing piece is
  machine-readable proof.
- Keep one positive, negative, boundary, and closure case per skill. This is enough to prove the
  lifecycle distinction without bloating eval files.
- Use registered `di-effect repo openspec ...` validation commands for closure checks because the
  static runner validates command-plane resolution.

---

## Validation

- `skill-eval --check --fail-on-findings` verifies all contracts and referenced skills.
- `skill-scan --check` verifies the new eval files do not create structural opportunities.
- OpenSpec, docs, and policy checks cover the integrated change.
