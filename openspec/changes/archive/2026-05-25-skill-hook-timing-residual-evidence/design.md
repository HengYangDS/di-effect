# Design: Skill Hook Timing Residual Evidence

---

## Problem

Hook timing JSONL files are retained Chronicle evidence. The current scanner reads the whole file
and treats any top-level `budget_exceeded=true` row as active `evaluate` meta-skill evidence.

That makes the report non-self-correcting. A subsequent in-budget hook run should close the timing
residual for opportunity discovery, while the historical JSONL still preserves the older fact.

---

## Decision

For approved hook timing files, scan parseable JSONL rows in order and keep only the latest
top-level budget posture:

- latest top-level `budget_exceeded=true` -> emit `candidate:meta:evaluate`
- latest parseable mapping without top-level `budget_exceeded=true` -> emit no hook timing row
- invalid rows -> ignored

This keeps the opportunity report focused on current residuals without deleting retained evidence.

---

## Alternatives Rejected

- Keep any historical overrun active forever: this overstates closed friction and can induce
  unnecessary meta-skill work.
- Add a second hook evidence registry: this would split authority away from the existing scanner.
- Use a broad time-window threshold now: this adds policy complexity without a current need; latest
  residual posture is enough to remove the false-positive loop.
