# Tooling and Process Decisions (DEC)

- **Last Updated**: 2026-04-11
- **Status**: Active
- **Reference map**: [Docs Index](../README.md)

DEC records govern durable operational, tooling, collaboration, and projection choices after
Tao, subject ownership, and architecture have already been resolved.

DEC records are **not** Architecture Decision Records (ADR). ADRs cover kernel, runtime,
package-ontology, and other durable architecture constraints and live in [`docs/adr/`](../adr/README.md).
DECs do not own live behavior either; subject behavior and change intent live in
[`openspec/specs/README.md`](../../openspec/specs/README.md) and
[`openspec/changes/README.md`](../../openspec/changes/README.md).

Superseded records are kept under [`archives/`](archives/) and are not part of the default reading
order.
New DECs should be created from the [DEC template](templates/dec-template.md).

## Boundary

Use the smallest authoritative surface that matches the change:

1. use `spec` when changing live behavior, contracts, acceptance semantics, or change closure;
1. escalate to `ADR` when changing kernel invariants, architecture boundaries, package ontology, or runtime truth;
1. use `DEC` when Tao and ADR already stand, but tooling, collaboration, projection, or operational policy still needs a durable ruling;
1. use a guide or runbook when no new durable decision is required.

The active highest-level collaboration DEC is [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md). It keeps `git worktree` as the canonical local parallel substrate and GitLab as the remote projection surface without turning either into a second truth center.

## Index

### Active

| DEC                                                                                     | Title                                                    | Topic           | Status   |
| --------------------------------------------------------------------------------------- | -------------------------------------------------------- | --------------- | -------- |
| [DEC-001](accepted/dec-001-open-spec-governance.md)                                     | OpenSpec Governance                                      | SDD workflow    | Accepted |
| [DEC-002](accepted/dec-002-architecture-tooling-structurizr.md)                         | Architecture Tooling (Structurizr)                       | Modeling tools  | Accepted |
| [DEC-003](accepted/dec-003-architecture-tooling-likec4.md)                              | Architecture Tooling (LikeC4)                            | Modeling tools  | Accepted |
| [DEC-004](accepted/dec-004-architecture-checks-python.md)                               | Python Architecture Checks                               | Quality tooling | Accepted |
| [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                              | OpenSpec-Only SDD Toolchain                              | SDD workflow    | Accepted |
| [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) | Worktree-First Local Collaboration and GitLab Projection | Collaboration   | Accepted |

### Superseded

| DEC                                                                            | Title                               | Superseded By                                                                           |
| ------------------------------------------------------------------------------ | ----------------------------------- | --------------------------------------------------------------------------------------- |
| [DEC-005](archives/dec-005-superseded-sdd-tooling-selection.md)                | Historical SDD Tooling Selection    | [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                              |
| [DEC-006](accepted/dec-006-enterprise-agentic-control-plane.md)                | Enterprise Agentic Control Plane    | [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) |
| [DEC-007](accepted/dec-007-provider-boundary-and-single-master-enforcement.md) | Provider Boundary and Single-Master | [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) |

______________________________________________________________________

## How to Create a New DEC

1. Copy [`templates/dec-template.md`](templates/dec-template.md) to `accepted/dec-NNN-short-slug.md`
1. Assign the next available number
1. Fill in all sections (Context, Decision, Consequences, Alternatives)
1. Submit for review; set status to `Accepted` once approved
1. Update this index table

______________________________________________________________________

## Directory Structure

```text
docs/dec/
├── README.md              ← this index
├── accepted/               ← active decisions
│   └── dec-NNN-*.md
├── archives/              ← superseded decisions
│   └── dec-NNN-*.md
└── templates/             ← decision template
    └── dec-template.md
```
