---
subject: di-effect:decision:open-spec-governance
role: decision
state: canonical
decision_id: DR-0042
decision_status: superseded
date: 2026-03-08
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0049
  formerly: DEC-001
  restored_from: 3bdc6e80e:docs/decisions/dec/accepted/dec-001-open-spec-governance.md
---

# DR-0042: OpenSpec Governance

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Scope**: OpenSpec governance | Change workflow | Capability specs
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Adopt OpenSpec as the repo-local governance layer with two directories:
  [OpenSpec specs](../../openspec/specs/README.md) (capability specs) and
  OpenSpec changes (change proposals).
- Capability specs (`openspec/specs/<capability>/spec.md`) capture material behavior and API
  contracts using a Requirements/Scenarios format.
- Optional boundary maps may live beside current truth at `openspec/specs/<capability>/design.md`.
- Change proposals use the folder-per-change pattern under
  OpenSpec changes.
- SSOT ADRs remain authoritative for core architecture decisions; OpenSpec governs spec-driven
  development workflow and change management.
- Tooling and process decisions are recorded on the [DEC surface](README.md).

---

## Context

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- The repo has accepted architecture ADRs under the [ADR index](README.md), covering
  framework, repository-kernel, and package-ontology decisions.
- A spec-delta gate in `spec_deltas.py` enforces that
  code changes include corresponding OpenSpec artifacts.
- OpenSpec provides a lightweight, repo-first governance layer aligned with the official workflow
  (`/opsx:propose` → `/opsx:apply` → `/opsx:archive`).
- The installed CLI and tracked shared OpenSpec skills describe specs in terms of capabilities, so
  repository-local governance must use the same semantic unit.

---

## Decision

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Two-directory model**: [OpenSpec specs](../../openspec/specs/README.md) for live
  capability specs and OpenSpec changes for change
  proposals. No separate `decisions/` directory — tooling and process decisions stay on the
  [DEC surface](README.md).
- **Capability specs**: Organized as `openspec/specs/<capability>/spec.md` with Purpose /
  Requirements / Scenarios structure. Live ownership is capability-local; broad concern buckets
  remain navigation groupings, not owner layers.
- **Boundary docs**: Optional `openspec/specs/<capability>/design.md` files clarify owned and
  excluded areas plus split/merge triggers, but `spec.md` remains the only normative current truth.
- **Folder-per-change**: Each change proposal is a folder under
  OpenSpec changes seeded by `.openspec.yaml` and
  completed with `proposal.md`, `tasks.md`, delta specs, and supporting documents before
  implementation; see Changes Structure.
- **Official tool reuse**: The repository reuses
  [`openspec/config.yaml`](../../openspec/config.yaml),
  di-effect repo `openspec` official status, di-effect repo `openspec` official instructions, and
  tracked shared workflow skills from `skills/README.md` as primary
  workflow surfaces. Repo-local gates and the tracked
  `skills/di-effect-openspec-governance/` surface extend those
  workflows rather than replacing them.
- **SSOT/ADR authority**: Core architecture decisions stay as `ADR-NNN-*.md` in the
  [ADR index](README.md). OpenSpec does not duplicate or override them.

---

## Alternatives Considered

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- SpecKit (GitHub) — rejected; heavyweight, rigid phase gates, Python setup (see DEC-008).
- SpecFact — rejected; optional DevOps adapter, not needed as core governance (see DEC-008).

---

## Consequences

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Code changes are expected to include a spec delta, enforced by
  `spec_deltas.py`.
- OpenSpec provides a lightweight change-tracking path without fragmenting SSOT.
- Capability specs serve as living documentation of current system requirements.
- Capability granularity can evolve through governed split and merge decisions instead of adding
  status layers or duplicating live truth.

---

## Evidence

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- OpenSpec official workflow: <https://github.com/Fission-AI/OpenSpec>
- Capability specs validated by `spec_deltas.py`
  (Purpose/Requirements/Scenarios format).
- Capability lifecycle: `openspec/specs/change-lifecycle/spec.md`
- Official surface reuse:
  `openspec/specs/official-surface-reuse/spec.md`
- Capability topology:
  `openspec/specs/taxonomy-governance/spec.md`

---

## Decision Change Ledger

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                              | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | -------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and OpenSpec boundary | Changes active ruling while preserving the decision identity.         | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-24 | Accepted     | Initial accepted OpenSpec governance record  | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |
