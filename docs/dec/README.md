# Tooling and Process Decisions (DEC)

- **Last Updated**: 2026-03-25
- **Status**: Active
- **Reference map**: [Docs Index](../README.md)

Operational and tooling decisions that govern SDD workflow, architecture modeling tools,
work-tracking control plane, and provider boundaries.

DEC records are **not** Architecture Decision Records (ADR). ADRs cover core framework
design choices and live in [`docs/adr/`](../adr/README.md).

Superseded records are kept under [`archives/`](archives/) and are not part of the default reading
order.
New DECs should be created from the [DEC template](templates/dec-template.md).

## Index

### Active

| DEC                                                                            | Title                               | Topic           | Status   |
| ------------------------------------------------------------------------------ | ----------------------------------- | --------------- | -------- |
| [DEC-001](accepted/dec-001-open-spec-governance.md)                            | OpenSpec Governance                 | SDD workflow    | Accepted |
| [DEC-002](accepted/dec-002-architecture-tooling-structurizr.md)                | Architecture Tooling (Structurizr)  | Modeling tools  | Accepted |
| [DEC-003](accepted/dec-003-architecture-tooling-likec4.md)                     | Architecture Tooling (LikeC4)       | Modeling tools  | Accepted |
| [DEC-004](accepted/dec-004-architecture-checks-python.md)                      | Python Architecture Checks          | Quality tooling | Accepted |
| [DEC-006](accepted/dec-006-enterprise-agentic-control-plane.md)                | Enterprise Agentic Control Plane    | Control plane   | Accepted |
| [DEC-007](accepted/dec-007-provider-boundary-and-single-master-enforcement.md) | Provider Boundary and Single-Master | Control plane   | Accepted |
| [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                     | OpenSpec-Only SDD Toolchain         | SDD workflow    | Accepted |

### Superseded

| DEC                                                             | Title                            | Superseded By                                              |
| --------------------------------------------------------------- | -------------------------------- | ---------------------------------------------------------- |
| [DEC-005](archives/dec-005-superseded-sdd-tooling-selection.md) | Historical SDD Tooling Selection | [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md) |

---

## How to Create a New DEC

1. Copy [`templates/dec-template.md`](templates/dec-template.md) to `accepted/dec-NNN-short-slug.md`
1. Assign the next available number
1. Fill in all sections (Context, Decision, Consequences, Alternatives)
1. Submit for review; set status to `Accepted` once approved
1. Update this index table

---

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
