# Design: Skill Relation Proof Validity

---

## Context

The relation coverage report compares declared activation-contract relations with proof cases that
exercise those relations. That comparison is evidentiary, not normative: the activation contract is
the SSOT for allowed relations, and proof coverage records whether valid proof evidence exists.

Before this change, relation coverage scanned raw proof YAML directly. It did not ask whether the
case would pass the same static proof validation used by the proof report.

---

## Goals / Non-Goals

**Goals:**

- Make relation coverage depend on passing proof cases.
- Reuse the existing case validator instead of duplicating proof-shape logic.
- Keep relation authority in `.config/tooling/repo/skill_activation_contracts.toml`.

**Non-Goals:**

- Do not execute proof prompts or validation commands.
- Do not require every optional relation to be proven.
- Do not create relation-specific proof files or side registries.

---

## Decisions

- Pass the known skill set into the relation coverage builder so it can reuse `evaluate_case(...)`.
- Ignore a relation case for coverage whenever `evaluate_case(...)` returns any finding. This makes
  relation coverage align with the report's `pass` status rather than raw YAML presence.
- Leave the original case findings in the proof report. If a case is weak or invalid, the user sees
  both the case finding and the uncovered relation posture.

---

## Risks / Trade-offs

- Risk: relation coverage can become stricter and expose gaps that were previously hidden by weak
  cases. That is intended; coverage should mean usable evidence, not merely a shape that names two
  skills.
- Trade-off: relation coverage now calls case validation while the report later validates cases for
  result rows. The extra pass is small and keeps the relation coverage module read-only and
  deterministic.

---

## Migration Plan

- Add the focused regression test.
- Update relation coverage and the report call site.
- Validate skill proof, skill scan, focused tests, OpenSpec, docs, and changed-scope policy.
- Archive after validation.

---

## Open Questions

- None.
