---
id: DEC-0001-open-spec-governance
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt OpenSPEC as the repo-local governance layer that lives in `openspec/specs/`, `openspec/decisions/`, and `openspec/changes/`.
supersedes:
superseded_by:
links:
  spec: openspec/specs/active/0001-open-spec-process.md
  change:
ssot_refs: []
---

# OpenSPEC Governance

## Summary

- Adopt OpenSPEC as the repo-local governance layer that lives in `openspec/specs/`, `openspec/decisions/`, and
  `openspec/changes/`.
- Use `openspec/specs/` for material behavior/API contracts and `openspec/decisions/` for durable choices.
- Use `openspec/changes/` for implementation deltas and risk/validation summaries.
- SSOT/ADR remain authoritative; OpenSPEC documents must reference SSOT/ADR instead of duplicating
  them.
- Promote any decision that changes architecture boundaries or conflicts with SSOT into an ADR and
  update SSOT as needed.

---

## Context

- The repo already has SSOT ADRs under `docs/ssot/adr/` and a spec delta gate in
  `scripts/checks/check_spec_deltas.py`.
- Repo-level `openspec/specs/`, `openspec/decisions/`, and `openspec/changes/` exist but require project-specific guidance.
- We need a lightweight, repo-first process that aligns with SSOT and avoids duplication.

---

## Decision

- Adopt OpenSPEC as the repo-local governance layer that lives in `openspec/specs/`, `openspec/decisions/`, and
  `openspec/changes/`.
- Use `openspec/specs/` for material behavior/API contracts and `openspec/decisions/` for durable choices.
- Use `openspec/changes/` for implementation deltas and risk/validation summaries.
- SSOT/ADR remain authoritative; OpenSPEC documents must reference SSOT/ADR instead of duplicating
  them.
- Promote any decision that changes architecture boundaries or conflicts with SSOT into an ADR and
  update SSOT as needed.

---

## Alternatives Considered

- No competing option was selected as the preferred decision.

---

## Consequences

- Code changes are expected to include a spec delta, aligned with the spec-delta check.
- OpenSPEC provides a lightweight pre-ADR path without fragmenting SSOT.
- Additional review overhead is required, but scope is explicit and MECE.

---

## Rollback Plan

- Revert the implementation linked in `links.change` and restore prior decision defaults.

---

## Evidence

- Decision rationale and validation references are captured in `Context` and linked artifacts.
