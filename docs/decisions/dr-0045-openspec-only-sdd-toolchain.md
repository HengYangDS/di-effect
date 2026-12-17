---
subject: di-effect:decision:openspec-only-sdd-toolchain
role: decision
state: canonical
decision_id: DR-0045
decision_status: superseded
date: 2026-03-21
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  supersedes: DR-0056
  superseded_by: DR-0049
  formerly: DEC-008
  restored_from: 3bdc6e80e:docs/decisions/dec/accepted/dec-008-openspec-only-sdd-toolchain.md
---

# DR-0045: OpenSpec-Only SDD Toolchain

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Supersedes**: DEC-005
- **Scope**: SDD toolchain | OpenSpec runtime | MCP/IDE bridge boundary
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

Adopt OpenSpec as the only SDD toolchain in this repository and remove external drift adapters from
the active runtime path.

---

## Context

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

The repository already runs on OpenSpec artifacts and OpenSpec CLI operations for day-to-day spec
lifecycle work. Running multiple SDD authoring systems in parallel adds ambiguity, duplicated
governance text, and avoidable operational overhead.

---

## Decision

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

1. OpenSpec is the only active SDD authoring tool in this repository.
1. Drift governance in active workflows uses repository-native checks and OpenSpec evidence.
1. MCP/IDE integration remains thin-bridge only: tool semantics come from upstream CLI behavior, not
   custom MCP semantics.

---

## Alternatives Considered

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

1. Keep multiple SDD authoring tools in active use: rejected due to governance ambiguity and
   duplicated maintenance burden.
1. Replace OpenSpec with another authoring tool: rejected due to migration cost and existing
   OpenSpec adoption across repo-local workflows.

---

## Consequences

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

1. Active docs, scripts, and MCP metadata must avoid deprecated authoring-tool references.
1. Probe and smoke evidence must validate OpenSpec contract only.
1. Historical records are retained under archive and must not be treated as active policy.

---

## Rollback Plan

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

1. Reopen this decision as draft and attach evidence showing OpenSpec-only path is insufficient.
1. Publish a new accepted decision with explicit migration and compatibility plan before any
   multi-tool reintroduction.

---

## Evidence

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

1. `docs/guides/reference/spec-workflow.md`
1. `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py`
   (implementation)
1. `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`
   (implementation)

---

## Decision Change Ledger

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                       | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and versioning | Changes active ruling while preserving the decision identity.         | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial OpenSpec-only SDD record      | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |
