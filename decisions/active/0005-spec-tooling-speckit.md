---
id: DEC-0005-spec-tooling-speckit
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt SpecKit as the primary authoring workflow for specs/plans/tasks in this repo.
supersedes:
superseded_by:
links:
  spec: specs/active/0005-quality-tooling-baseline.md
  change:
ssot_refs: []
---

# Spec Tooling Selection (SpecKit)

## Summary

- Adopt SpecKit as the primary authoring workflow for specs/plans/tasks in this repo.
- Keep OpenSPEC as the governance layer; store artifacts under `specs/` and `decisions/`.
- Treat SpecFact as optional enforcement/sync tooling for brownfield validation, not the default
  authoring path.
- Revisit GitLab-specific integrations only if a supported adapter appears; otherwise keep specs
  repo-local.

---

## Context

- OpenSPEC governance already defines repo-local specs/decisions/changes (see
  `decisions/active/0001-open-spec-governance.md`).
- The repo needs a spec-driven workflow that keeps spec/plan/tasks in-repo and is agent-agnostic.
- Evaluated SpecKit (spec-driven workflow with specify CLI and `/speckit.*` phases) and SpecFact
  (brownfield-first CLI that can sync with SpecKit/OpenSPEC and adds contract enforcement).

---

## Decision

- Adopt SpecKit as the primary authoring workflow for specs/plans/tasks in this repo.
- Keep OpenSPEC as the governance layer; store artifacts under `specs/` and `decisions/`.
- Treat SpecFact as optional enforcement/sync tooling for brownfield validation, not the default
  authoring path.
- Revisit GitLab-specific integrations only if a supported adapter appears; otherwise keep specs
  repo-local.

---

## Alternatives Considered

- No competing option was selected as the preferred decision.

---

## Consequences

- Spec authoring follows SpecKit phases while remaining repo-local and SSOT-aligned.
- Optional enforcement can be layered later without changing the authoring format.

---

## Rollback Plan

- Revert the implementation linked in `links.change` and restore prior decision defaults.

---

## Evidence

- Decision rationale and validation references are captured in `Context` and linked artifacts.
