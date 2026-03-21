---
id: DEC-01-open-spec-governance
status: accepted
owner: unassigned
date: 2026-03-08
updated: 2026-03-22
summary: Adopt OpenSpec as the repo-local governance layer with domain specs and folder-per-change workflow.
supersedes:
superseded_by:
links:
  spec: openspec/specs/governance/spec.md
---

# OpenSpec Governance

- **Last Updated**: 2026-03-22
- **Status**: Accepted
- **Reference map**: [DEC Index](README.md)

---

## Summary

- Adopt OpenSpec as the repo-local governance layer with two directories:
  `openspec/specs/` (domain specs) and `openspec/changes/` (change proposals).
- Domain specs (`openspec/specs/<domain>/spec.md`) capture material behavior and API contracts
  using a Requirements/Scenarios format.
- Change proposals use the folder-per-change pattern under `openspec/changes/`.
- SSOT ADRs remain authoritative for core architecture decisions; OpenSpec governs
  spec-driven development workflow and change management.
- Tooling/process decisions are recorded as `DEC-NNNN-*.md` in `docs/ssot/adr/`.

---

## Context

- The repo has core architecture ADRs (`ADR-001` through `ADR-037`) under
  `docs/ssot/adr/current/` covering framework design decisions.
- A spec-delta gate in `scripts/checks/check_spec_deltas.py` enforces that code changes
  include corresponding spec updates.
- OpenSpec provides a lightweight, repo-first governance layer aligned with the official
  OpenSpec workflow (`/opsx:propose` → `/opsx:apply` → `/opsx:archive`).

---

## Decision

- **Two-directory model**: `openspec/specs/` for domain specs and `openspec/changes/`
  for change proposals. No separate `decisions/` directory — tooling/process decisions
  go to `docs/ssot/dec/DEC-*.md`.
- **Domain specs**: Organized as `openspec/specs/<domain>/spec.md` with
  Purpose / Requirements / Scenarios structure. Current domains: `governance`,
  `architecture`, `quality`, `agentic`.
- **Folder-per-change**: Each change proposal is a folder under `openspec/changes/`
  containing at minimum `proposal.md`, optionally `.openspec.yaml`, `spec.md`
  (delta spec), and supporting documents.
- **SSOT/ADR authority**: Core architecture decisions stay as `ADR-NNN-*.md` in
  `docs/ssot/adr/current/`. OpenSpec does not duplicate or override them.

---

## Alternatives Considered

- SpecKit (GitHub) — rejected; heavyweight, rigid phase gates, Python setup
  (see DEC-08).
- SpecFact — rejected; optional DevOps adapter, not needed as core governance
  (see DEC-08).

---

## Consequences

- Code changes are expected to include a spec delta, enforced by `check_spec_deltas.py`.
- OpenSpec provides a lightweight change-tracking path without fragmenting SSOT.
- Domain specs serve as living documentation of system requirements.

---

## Evidence

- OpenSpec official workflow: <https://github.com/Fission-AI/OpenSpec>
- Domain specs validated by `check_spec_deltas.py` (Purpose/Requirements/Scenarios format).
