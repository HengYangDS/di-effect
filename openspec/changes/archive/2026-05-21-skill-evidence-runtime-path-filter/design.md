# Design: Filter Runtime Paths From Skill Evidence Gaps

---

## Context

Evidence files can mention paths to the evidence and report artifacts that produced them. Those
paths are useful provenance, but they are not tracked source surfaces that should acquire skill
activation contracts.

---

## Decisions

- Filter `var/**` only at the uncovered-path candidate stage. This keeps retained evidence readable
  while preventing recursive runtime artifact paths from becoming coverage backlog.
- Keep unknown-skill and meta-skill mining unchanged because those signals are semantic text
  signals, not activation path coverage.
- Use the existing ignored-path mechanism rather than adding a parallel registry.

---

## Validation

- Unit tests cover repeated runtime `var/**` paths in evidence.
- `skill-scan --check` verifies local evidence no longer emits runtime-path coverage gaps.
- OpenSpec, docs, layout, import, and policy checks cover the integrated change.
