---
id: DEC-001-open-spec-governance
status: accepted
owner: unassigned
date: 2026-03-08
updated: 2026-03-24
summary: Adopt OpenSpec as the repo-local governance layer with capability specs and folder-per-change workflow.
supersedes:
superseded_by:
links:

  - openspec/specs/change-lifecycle/spec.md
  - openspec/specs/official-surface-reuse/spec.md
  - openspec/specs/taxonomy-governance/spec.md
---

# OpenSpec Governance

- **Last Updated**: 2026-03-24
- **Status**: Accepted
- **Reference map**: [DEC Index](../README.md)

## Summary

- Adopt OpenSpec as the repo-local governance layer with two directories:
  [OpenSpec specs](../../../openspec/specs/README.md) (capability specs) and
  [OpenSpec changes](../../../openspec/changes/README.md) (change proposals).
- Capability specs (`openspec/specs/<capability>/spec.md`) capture material behavior and API contracts
  using a Requirements/Scenarios format.
- Optional boundary maps may live beside current truth at `openspec/specs/<capability>/design.md`.
- Change proposals use the folder-per-change pattern under
  [OpenSpec changes](../../../openspec/changes/README.md).
- SSOT ADRs remain authoritative for core architecture decisions; OpenSpec governs
  spec-driven development workflow and change management.
- Tooling and process decisions are recorded on the [DEC surface](../README.md).

______________________________________________________________________

## Context

- The repo has core architecture ADRs (`ADR-001` through `ADR-037`) under the
  [ADR index](../../adr/adr-index.md), covering framework design decisions.
- A spec-delta gate in [`scripts/checks/check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py) enforces that code changes
  include corresponding OpenSpec artifacts.
- OpenSpec provides a lightweight, repo-first governance layer aligned with the official
  workflow (`/opsx:propose` → `/opsx:apply` → `/opsx:archive`).
- The installed CLI and tracked shared OpenSpec skills describe specs in terms of capabilities,
  so repository-local governance must use the same semantic unit.

______________________________________________________________________

## Decision

- **Two-directory model**: [OpenSpec specs](../../../openspec/specs/README.md) for live
  capability specs and [OpenSpec changes](../../../openspec/changes/README.md) for change
  proposals. No separate `decisions/` directory — tooling and process decisions stay on the
  [DEC surface](../README.md).
- **Capability specs**: Organized as `openspec/specs/<capability>/spec.md` with
  Purpose / Requirements / Scenarios structure. Live ownership is capability-local; broad concern
  buckets remain navigation groupings, not owner layers.
- **Boundary docs**: Optional `openspec/specs/<capability>/design.md` files clarify owned and
  excluded areas plus split/merge triggers, but `spec.md` remains the only normative current truth.
- **Folder-per-change**: Each change proposal is a folder under [OpenSpec changes](../../../openspec/changes/README.md)
  seeded by `.openspec.yaml` and completed with `proposal.md`, `tasks.md`,
  delta specs, and supporting documents before implementation; see
  [Changes Structure](../../../openspec/changes/README.md#structure).
- **Official tool reuse**: The repository reuses [`openspec/config.yaml`](../../../openspec/config.yaml), `openspec status`,
  `openspec instructions`, and tracked shared workflow skills from
  [`skills/README.md`](../../../skills/README.md) as primary workflow surfaces. Repo-local gates
  and the tracked [`skills/di-effect-openspec-workflow/`](../../../skills/di-effect-openspec-workflow/) surface extend those
  workflows rather than replacing them.
- **SSOT/ADR authority**: Core architecture decisions stay as `ADR-NNN-*.md` in the
  [ADR index](../../adr/adr-index.md). OpenSpec does not duplicate or override them.

______________________________________________________________________

## Alternatives Considered

- SpecKit (GitHub) — rejected; heavyweight, rigid phase gates, Python setup
  (see DEC-08).
- SpecFact — rejected; optional DevOps adapter, not needed as core governance
  (see DEC-08).

______________________________________________________________________

## Consequences

- Code changes are expected to include a spec delta, enforced by
  [`check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py).
- OpenSpec provides a lightweight change-tracking path without fragmenting SSOT.
- Capability specs serve as living documentation of current system requirements.
- Capability granularity can evolve through governed split and merge decisions instead of
  adding status layers or duplicating live truth.

______________________________________________________________________

## Evidence

- OpenSpec official workflow: <https://github.com/Fission-AI/OpenSpec>
- Capability specs validated by
  [`check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py)
  (Purpose/Requirements/Scenarios format).
- Capability lifecycle: [`openspec/specs/change-lifecycle/spec.md`](../../../openspec/specs/change-lifecycle/spec.md)
- Official surface reuse:
  [`openspec/specs/official-surface-reuse/spec.md`](../../../openspec/specs/official-surface-reuse/spec.md)
- Capability topology:
  [`openspec/specs/taxonomy-governance/spec.md`](../../../openspec/specs/taxonomy-governance/spec.md)
