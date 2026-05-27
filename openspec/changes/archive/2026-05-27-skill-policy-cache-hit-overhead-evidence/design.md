# Design: Skill Policy Cache-Hit Overhead Evidence

---

## Decision

Extend the existing hook timing evidence enrichment path instead of adding a new evidence category
or timing scanner. The policy runtime already emits `slowest_cached` next to `slowest_executed`;
skill opportunity discovery should preserve that field when it has already matched the relevant
full-policy timing row.

---

## Rationale

- `skill-scan` remains the SSOT for skill opportunity artifacts; this avoids another backlog or
  report surface.
- The activation contract and proof ledger remain unchanged because ownership is already
  `di-effect-skill-portfolio-governance` and the gap is evidence quality, not routing topology.
- Bounded top-N formatting keeps source detail compact and consistent with slow executed steps.
- Keeping the detail inside the hook timing opportunity prevents false growth pressure: slow
  cache-hit probes should lead to targeted timing/cache work, not to a new skill by default.

---

## Reuse

- Reuse the existing policy timing JSONL rows and canonical bounded readers.
- Reuse the existing hook timing overrun matching tolerance and opportunity row shape.
- Reuse the existing `slowest` formatter with a field key parameter rather than introducing a
  parallel formatter.
