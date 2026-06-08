---
id: DEC-008-openspec-only-sdd-toolchain
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-03-21
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Adopt OpenSpec as the only SDD toolchain and remove external drift adapters from active runtime.
supersedes: docs/decisions/dec/archive/dec-005-superseded-sdd-tooling-selection.md
superseded_by:
links:
---

# DEC-008: OpenSpec-Only SDD Toolchain

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-03-21
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Supersedes**: DEC-005
- **Scope**: SDD toolchain | OpenSpec runtime | MCP/IDE bridge boundary
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

Adopt OpenSpec as the only SDD toolchain in this repository and remove external drift adapters from
the active runtime path.

---

## Context

The repository already runs on OpenSpec artifacts and OpenSpec CLI operations for day-to-day spec
lifecycle work. Running multiple SDD authoring systems in parallel adds ambiguity, duplicated
governance text, and avoidable operational overhead.

---

## Decision

1. OpenSpec is the only active SDD authoring tool in this repository.
1. Drift governance in active workflows uses repository-native checks and OpenSpec evidence.
1. MCP/IDE integration remains thin-bridge only: tool semantics come from upstream CLI behavior, not
   custom MCP semantics.

---

## Alternatives Considered

1. Keep multiple SDD authoring tools in active use: rejected due to governance ambiguity and
   duplicated maintenance burden.
1. Replace OpenSpec with another authoring tool: rejected due to migration cost and existing
   OpenSpec adoption across repo-local workflows.

---

## Consequences

1. Active docs, scripts, and MCP metadata must avoid deprecated authoring-tool references.
1. Probe and smoke evidence must validate OpenSpec contract only.
1. Historical records are retained under archive and must not be treated as active policy.

---

## Rollback Plan

1. Reopen this decision as draft and attach evidence showing OpenSpec-only path is insufficient.
1. Publish a new accepted decision with explicit migration and compatibility plan before any
   multi-tool reintroduction.

---

## Evidence

1. [`docs/guides/reference/spec-workflow.md`][guide-spec-workflow]
1. `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py`
   ([implementation][implementation-toolchain-probe-implementation])
1. `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`
   ([implementation][implementation-spec-native-implementation])

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                       | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and versioning | Changes active ruling while preserving the decision identity.         | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial OpenSpec-only SDD record      | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |

[guide-spec-workflow]: ../../../guides/reference/spec-workflow.md
[implementation-spec-native-implementation]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py
[implementation-toolchain-probe-implementation]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py
