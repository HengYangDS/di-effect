---
id: SPEC-0001-open-spec-process
status: accepted
owner: unassigned
date: 2026-03-08
summary: Provide a minimal, repo-local spec workflow that complements SSOT/ADR.
links:
  decision: decisions/active/0001-open-spec-governance.md
  change:
ssot_refs: []
---

# OpenSPEC Process

## Summary

- Provide a minimal, repo-local spec workflow that complements SSOT/ADR.

---

## Context

- `specs/`, `decisions/`, and `changes/` exist but are currently thin.
- The repo enforces spec deltas for code changes.
- SSOT/ADR are the authoritative sources for architecture decisions.

---

## Goals

- Provide a minimal, repo-local spec workflow that complements SSOT/ADR.
- Ensure every material change has explicit intent, constraints, and validation.
- Keep documentation MECE and avoid duplication.

---

## Non-Goals

- Replacing SSOT or ADRs.
- Capturing exploratory research (use `docs/research/`).
- Defining new architecture without an ADR.

---

## Scope

- Applies to repo-level changes in `packages/`, `examples/`, `scripts/`, `tools/`, and `tests/`.
- Covers specs, decisions, and change notes.

---

## Interfaces

- Spec templates: `specs/template.md`, `decisions/template.md`, `changes/template.md`.
- Validation gate: `scripts/checks/check_spec_deltas.py`.

---

## Data Contracts

Not applicable. OpenSPEC is documentation only.

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- SSOT remains authoritative.
- No new top-level folders without SSOT approval.
- Reference existing SSOT/ADR entries instead of duplicating them.

---

## Risks

- Extra process overhead.
- Drift if OpenSPEC docs are not promoted to SSOT when needed.

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- Spec delta check passes for code changes.
- Reviewers confirm alignment with SSOT/ADR and documented risks.

---

## Rollout

- Immediate for new work; prior changes are not backfilled unless needed.

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
