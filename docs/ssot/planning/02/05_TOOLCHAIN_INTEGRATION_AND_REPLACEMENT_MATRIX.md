# Toolchain Integration and Replacement Matrix

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Provide one explicit selection and replacement matrix so the team can reuse mature ecosystem tools
without creating project-local wheel reinvention.

---

## Canonical Override

This file is a migration snapshot. Current target-state authority is:

- `docs/local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md`
- `docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md`

---

## Selection Criteria

- Deterministic behavior under unattended execution.
- Clear boundary responsibilities with minimal overlap.
- Strong automation interfaces (CLI and/or MCP).
- Enterprise internal compatibility (GitLab-first, Docker-first, private deployment).
- Low migration friction and measurable operational value.

---

## Capability Matrix

| Capability                      | Primary Tool               | Optional Adapter                 | Why Primary                                     | Replacement Trigger                                                  |
| ------------------------------- | -------------------------- | -------------------------------- | ----------------------------------------------- | -------------------------------------------------------------------- |
| Repo-level design governance    | OpenSpec                   | SpecKit (authoring acceleration) | Strong spec/decision/change contract            | Cannot enforce structured deltas                                     |
| Spec authoring bootstrap        | SpecKit                    | native template path             | Fast initialization of structured specs         | Template quality degrades below governance baseline                  |
| Code-spec drift detection       | SpecFact                   | custom audit scripts             | Purpose-built divergence detection              | False positives/negatives exceed agreed threshold                    |
| Task control plane              | GitLab-first provider      | YouTrack adapter                 | Enterprise default and existing operations fit  | Provider cannot satisfy governance SLAs                              |
| Task orchestration automation   | Scripted workflow adapters | Provider-native planning APIs    | Deterministic and provider-bound execution path | Violates single-master/provider boundary invariants                  |
| Parallel work package execution | Git worktree orchestration | optional CLI helpers             | Native repository isolation and low coupling    | Cannot preserve package isolation guarantees                         |
| Runtime determinism             | Docker-first policy        | local dev convenience mode       | Reproducible gates and release behavior         | Container execution cannot satisfy critical flow latency/reliability |
| IDE interaction                 | IDE-neutral via MCP        | JetBrains/VSCode-specific UX     | Prevents platform lock-in                       | IDE adapter cannot preserve workflow contracts                       |

---

## Integration Rules

- OpenSpec is mandatory for behavior-changing work; no execution without spec linkage.
- GitLab-first is mandatory as primary control plane; adapters cannot become dual-master truth.
- Provider boundary is mandatory for all work-tracking integrations.
- Docker-first is mandatory for release-critical and policy-critical flows.
- SpecFact drift reports must feed back into task planning and OpenSpec updates.

---

## Replacement Protocol

1. Record replacement proposal in OpenSpec change note.
1. Define objective success criteria and migration rollback criteria.
1. Run dual evaluation in a bounded pilot stage.
1. Publish evidence and architecture decision update.
1. Remove superseded path entirely after acceptance.

---

## Rejected Patterns

- Ad hoc tool switching without OpenSpec evidence.
- Per-repository custom orchestration that duplicates mature ecosystem behavior.
- IDE-coupled process logic as a source of truth.
- Keeping backward compatibility layers after cutover acceptance.

---

## Acceptance Criteria

- Every core capability has one primary owner tool and explicit adapter boundaries.
- Every replacement path has objective trigger and rollback criteria.
- No capability remains in ambiguous ownership across two primary tools.

Runtime implementation details for external tool images and compose surfaces are defined in
`08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md`.
