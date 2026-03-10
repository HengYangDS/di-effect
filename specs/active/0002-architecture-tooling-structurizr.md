---
id: SPEC-0002-architecture-tooling-structurizr
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt a single architecture modeling tool that exports to Mermaid for docs and reviews.
links:
  decision: decisions/active/0002-architecture-tooling-structurizr.md
  change: changes/archive/2026-02/2026-02-23-architecture-tooling.md
ssot_refs: []
---

# Architecture Tooling Baseline (Structurizr)

## Summary

- Adopt a single architecture modeling tool that exports to Mermaid for docs and reviews.

---

## Context

- Status: Superseded by `specs/active/0003-architecture-tooling-likec4.md`.

- The repo standardizes diagrams on Mermaid 9.1.7 with lint/render gates.

- Architecture documentation needs a source-of-truth model that can export to Mermaid without drift.

- OpenSPEC should remain repo-local and defer architecture boundary changes to ADRs.

---

## Goals

- Adopt a single architecture modeling tool that exports to Mermaid for docs and reviews.
- Keep the tooling CLI-friendly and compatible with Windows and CI usage.
- Preserve existing Mermaid lint/render gates without new diagram types.

---

## Non-Goals

- Replacing SSOT/ADR workflows.
- Introducing new diagram grammars into SSOT documents.
- Auto-generating diagrams for every package without explicit spec demand.

---

## Scope

- Architecture modeling for repo-level views and cross-package boundaries.
- Diagrams used in specs/decisions/changes and (when promoted) SSOT/ADR.

---

## Interfaces

- Source format: Structurizr DSL workspace files.
- Export: Structurizr CLI export to Mermaid flowcharts.
- Render/lint: existing Mermaid checks in `scripts/checks/check_mermaid_*`.

---

## Data Contracts

Not applicable. Outputs are Mermaid diagrams for documentation.

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- Mermaid must remain v9.1.7 compatible and use approved diagram types.
- Do not introduce new top-level folders; future assets belong under `docs/`.
- SSOT remains authoritative; any architecture boundary change requires an ADR.

---

## Risks

- Exported diagrams may exceed Mermaid label limits.
- Structurizr model drift if not reviewed alongside code changes.
- Structurizr CLI is in maintenance mode; we may need to migrate to new tooling when stable.

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- Mermaid lint and render checks pass on exported diagrams.
- Reviewers confirm alignment with SSOT/ADR before promotion.

---

## Rollout

- Pilot on one cross-package architecture view.
- If accepted, document the model location and export instructions in a follow-up change note.

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
