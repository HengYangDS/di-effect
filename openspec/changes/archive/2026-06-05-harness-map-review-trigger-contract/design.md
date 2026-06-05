# Design: harness-map-review-trigger-contract

---

## Context

The harness map has moved from prose research into a checked machine map, a read-only doctor, and a
status report. The dossier still has two useful sections outside the machine contract: open design
questions and review triggers.

Those sections do not represent unfinished residue. They are maintenance posture: unresolved design
questions that need a decision surface when selected, and trigger conditions that should cause a
harness re-evaluation.

---

## Goals / Non-Goals

**Goals:**

- Add maintenance questions and review triggers to the machine-readable harness map.
- Validate these rows in the existing read-only doctor.
- Project these rows in the generated status report without changing closed residue status.
- Keep the dossier and map semantically aligned.

**Non-Goals:**

- No generated DocOS artifact.
- No new lifecycle authority or runtime state.
- No remote reference refresh.
- No branch or worktree cleanup outside this task.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Existing `agent-surface-contracts` capability and official change archive lifecycle.

- Repo-local extensions retained:

  - `docs/_meta/agent_harness_surface_map.json` remains the machine map.
  - `di-effect repo check governance agent-harness` remains the read-only validator.
  - `di-effect repo check governance agent-harness-status` remains the derived projection.

- Rejected parallel workflow:

  - A separate maintenance ledger is rejected because these rows are part of the harness map
    posture, not a new lifecycle surface.

---

## Decisions

- Keep maintenance questions distinct from residue: open questions can exist while status remains
  closed, because no accepted closure commitment is pending.
- Require each maintenance question to name a decision surface: this prevents unresolved design
  prompts from becoming unowned prose.
- Require each review trigger to carry a required action: this makes the trigger operational without
  creating automatic mutation.
- Project counts and row tuples in the status report: JSON consumers can inspect posture directly,
  while the human summary remains compact.

---

## Risks / Trade-offs

- More map fields increase fixture upkeep. Mitigation: focused fixture helpers model valid rows.
- Review triggers can become stale. Mitigation: the doctor requires non-empty action text and the
  dossier remains the explanatory research surface.
- Open questions could be mistaken for open residue. Mitigation: names and status projection keep
  them separate from `residue_status`.

---

## Migration Plan

- Add rows to the machine map.
- Extend the row-content validator with maintenance question and review trigger validation.
- Extend the status report summary and JSON projection.
- Add focused tests and archive the OpenSpec change after validation.

---

## Open Questions

- None for this bounded change.
