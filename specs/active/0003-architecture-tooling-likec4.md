---
id: SPEC-0003-architecture-tooling-likec4
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt LikeC4 CLI for architecture modeling with Mermaid export.
links:
  decision: decisions/active/0003-architecture-tooling-likec4.md
  change: changes/archive/2026-02/2026-02-23-architecture-tooling.md
ssot_refs: []
---

# Architecture Tooling Baseline (LikeC4)

## Summary

- Adopt LikeC4 CLI for architecture modeling with Mermaid export.

---

## Context

- The repo standardizes diagrams on Mermaid 9.1.7 with lint/render gates.
- We need a source-of-truth architecture model that exports Mermaid without drift.
- Team workflows require reproducible tooling with pinned versions.

---

## Goals

- Adopt LikeC4 CLI for architecture modeling with Mermaid export.
- Keep tooling reproducible via lockfiles while storing runtime state under `var/`.
- Preserve existing Mermaid lint/render gates and diagram rules.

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

- Tool config: `tools/likec4/package.json` + `tools/likec4/package-lock.json`.
- Wrapper module: `di_effect_tooling.tools.likec4` (invoke with `python -m di_effect_tooling.tools.likec4`).
- Node baseline: `.node-version` (Node 24 LTS).
- Export: LikeC4 CLI `gen mermaid` (via wrapper).

---

## Data Contracts

Not applicable. Outputs are Mermaid diagrams for documentation.

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- Mermaid must remain v9.1.7 compatible and use approved diagram types.
- Tool runtime state belongs under `var/tools/likec4` and `var/tools/npm-cache`.
- LikeC4 requires Node >= 22.22; baseline on Node 24 LTS via `.node-version`.
- SSOT remains authoritative; any architecture boundary change requires an ADR.

---

## Risks

- Node toolchain adds operational overhead for Python-first contributors.
- Exported diagrams may exceed Mermaid label limits without review.
- LikeC4 CLI/DSL changes may require lockfile updates.

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- Mermaid lint and render checks pass on exported diagrams.
- Reviewers confirm alignment with SSOT/ADR before promotion.

---

## Rollout

- Land tooling baseline and wrapper script.
- Pilot on one cross-package architecture view.
- If accepted, document model locations and export steps in a follow-up change note.

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
