# Spec Workflow (SpecKit)

- **Status**: Active
- **Last Updated**: 2026-03-17
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

---

## Scope

- Applies to repo-local specs/decisions/changes.
- Complements OpenSpec toolchain governance and SSOT/ADR.
- CLI-first is the default path (`specify` and OpenSpec CLI). Slash commands are optional bridge
  capabilities via AI coding agents.

Boundary note:

1. OpenSpec official default layout is `openspec/specs/...` and `openspec/changes/...`.
2. This repo currently uses `specs/changes/decisions` as repo-local contract.
3. Do not treat repo-local layout names as OpenSpec official layout names.

---

## Repo-Local SpecKit Phases

| Phase                                                | Purpose                                                                  | Artifact anchor                                |
| ---------------------------------------------------- | ------------------------------------------------------------------------ | ---------------------------------------------- |
| Intake (`speckit.intake`)                            | Problem statement, context, constraints.                                 | `specs/active/NNNN-topic.md`                   |
| (Context/Goals/Non-Goals)                            |                                                                          |                                                |
| Shape (`speckit.shape`)                              | Scope, interfaces, data contracts, risks.                                | `specs/active/NNNN-topic.md`                   |
| (Scope/Interfaces/Data Contracts/Risks)              |                                                                          |                                                |
| Validate (`speckit.validate`)                        | Tests, metrics, rollout checks.                                          | `specs/active/NNNN-topic.md`                   |
| (Validation/Rollout) + `changes/YYYY-MM-DD-topic.md` |                                                                          |                                                |
| Deliver (`speckit.deliver`)                          | Implement and record deltas; add ADRs for architecture boundary changes. | `changes/active/` + `decisions/active/` or ADR |

Phase tags are optional; capture them as headings or checklist items in the spec.

---

## Templates

- `specs/template.md` for spec content and SpecKit checkpoints.
- `changes/template.md` for implementation deltas and validation notes.
- `decisions/template.md` for durable choices.

---

## Validation Gates

- Spec delta check enforces at least one of `specs/active/`, `changes/active/`, or `decisions/active/` for code changes.
- Promote architecture boundary changes to SSOT ADRs.

---

## Storage Rules

- All SpecKit artifacts remain repo-local under `specs/`, `changes/`, and `decisions/`.
- Root folders are control surfaces; active artifacts belong under `active/`.
- External tooling output is acceptable only if committed into those folders.
- For target-state tool-boundary and invocation contract, follow
  `docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md`.

---

## References

- `decisions/active/0005-spec-tooling-speckit.md`
- `decisions/active/0001-open-spec-governance.md`
- `specs/README.md`
