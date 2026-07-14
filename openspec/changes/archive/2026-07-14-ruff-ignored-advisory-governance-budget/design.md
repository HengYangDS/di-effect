# Design: Restore Strict Ruff Advisory No-Growth

---

## Context

The strict ignored-advisory audit enforces both global and path-root no-growth budgets. A Python
epoch validation message added after the budget was established produces one additional `E501` in
`packages/di-effect-governance`, while all other advisory dimensions remain within budget.

---

## Goals / Non-Goals

**Goals:**

- Remove the newly introduced diagnostic at its canonical source.
- Preserve the emitted blocker reason and all Python epoch behavior.
- Restore the existing strict proof contract without weakening it.

**Non-Goals:**

- Refresh, raise, or otherwise alter advisory budgets.
- Repair historical diagnostics outside the measured one-line regression.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The standard change, validation, and archive lifecycle.

- Repo-local extensions retained:

  - `proof-baseline` owns the repository strict-quality proof invariant and its configured no-growth
    budgets.

- Rejected parallel workflow:

  - A budget adjustment would preserve the diagnostic instead of repairing its canonical owner and
    would weaken the no-growth proof contract.

---

## Decisions

- Keep `proof-baseline` as the only live capability owner because this change concerns a minimum
  quality acceptance gate, not the Python epoch's public behavior.
- Split the existing blocker-reason literal with Python's implicit string concatenation. This
  removes only the new `E501` while preserving the exact runtime string.
- Record an explicit harness exclusion in the canonical dossier: the OpenSpec carrier documents a
  narrow proof-baseline repair and changes no agent-harness behavior, authority, or topology.

---

## Risks / Trade-offs

- Risk: altering the reason text could change downstream diagnostic output. Mitigation: preserve the
  literal content and run focused Python epoch tests.
- Trade-off: the historical E501 in the same module remains. It is within the existing budget and
  outside this one-regression repair.

---

## Migration Plan

- Run the strict advisory audit to record the 30/29 failure.
- Apply the message-wrap repair and validate the 29/29 result.
- Run focused semantics, changed-scope policy, official OpenSpec validation, then archive the
  completed change.

---

## Open Questions

- None.
