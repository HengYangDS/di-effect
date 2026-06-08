---
Status: stable
Date: 2026-05-13
---

# DEC Index

- **Status**: Active
- **Last Updated**: 2026-05-13
- **Reference map**: This document

---

## Purpose

This file is the SSOT for DEC reading order and dependency navigation. It does not renumber DECs or
change filenames.

---

## Rules

- DEC IDs are stable and never re-ordered.
- Reading order is defined here, not by numeric IDs.
- New DECs append with the next available number.
- Superseded DECs remain but are excluded from the default reading order.
- DEC files live under [`accepted/`](accepted/) (`accepted/dec-###-slug.md`); superseded DECs are
  stored under [`archive/`](archive/).

---

## Status Legend

- Accepted: decision is stable and binding.
- Draft: decision is not finalized; dependents should be Draft or explicitly provisional.
- Superseded: replaced by another DEC, kept for history.

---

## Index

<!-- decision-record-index:begin -->

### Accepted

| DEC                                                                                        | Title                                                       | Authority                     | Version | Changed    | Reviewed   |
| ------------------------------------------------------------------------------------------ | ----------------------------------------------------------- | ----------------------------- | ------- | ---------- | ---------- |
| [DEC-001](accepted/dec-001-open-spec-governance.md)                                        | OpenSpec Governance                                         | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-003](accepted/dec-003-architecture-tooling-likec4.md)                                 | Architecture Tooling Baseline (LikeC4)                      | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-004](accepted/dec-004-architecture-checks-python.md)                                  | Python Architecture Checks                                  | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                                 | OpenSpec-Only SDD Toolchain                                 | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)    | Worktree-First Local Collaboration and GitLab Projection    | Tooling and process authority | 1.4     | 2026-05-14 | 2026-05-14 |
| [DEC-010](accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md) | Whole-Repo Structural Compression and Reuse-First Execution | Tooling and process authority | 1.0     | 2026-04-18 | 2026-05-13 |
| [DEC-011](accepted/dec-011-single-command-plane-and-directive-driven-convergence.md)       | Single Command Plane and Directive-Driven Convergence       | Tooling and process authority | 1.2     | 2026-05-13 | 2026-05-13 |

### Superseded

| DEC                                                                           | Title                                           | Authority                     | Version | Changed    | Reviewed   |
| ----------------------------------------------------------------------------- | ----------------------------------------------- | ----------------------------- | ------- | ---------- | ---------- |
| [DEC-002](archive/dec-002-architecture-tooling-structurizr.md)                | Architecture Tooling Baseline (Structurizr)     | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-005](archive/dec-005-superseded-sdd-tooling-selection.md)                | Historical SDD Tooling Selection                | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-006](archive/dec-006-enterprise-agentic-control-plane.md)                | Enterprise Agentic Control Plane                | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-007](archive/dec-007-provider-boundary-and-single-master-enforcement.md) | Provider Boundary and Single-Master Enforcement | Tooling and process authority | 1.1     | 2026-05-12 | 2026-05-13 |

<!-- decision-record-index:end -->

---

## Reading Order

### Governance and specification flow

- DEC-001 OpenSpec Governance (Accepted)
- DEC-008 OpenSpec-Only SDD Toolchain (Accepted)

### Architecture tooling

- DEC-003 Architecture Tooling Baseline (LikeC4) (Accepted)
- DEC-004 Python Architecture Checks (Accepted)

### Collaboration and command plane

- DEC-009 Worktree-First Local Collaboration and GitLab Projection (Accepted)
- DEC-010 Whole-Repo Structural Compression and Reuse-First Execution (Accepted)
- DEC-011 Single Command Plane and Directive-Driven Convergence (Accepted)

### Superseded - not in reading order

- DEC-002 Architecture Tooling Baseline (Structurizr) (Superseded; archived under
  [dec-002-architecture-tooling-structurizr.md][decision-dec-002-architecture-tooling-structurizr])
- DEC-005 Historical SDD Tooling Selection (Superseded; archived under
  [dec-005-superseded-sdd-tooling-selection.md][decision-dec-005-superseded-sdd-tooling-selection])
- DEC-006 Enterprise Agentic Control Plane (Superseded; archived under
  [dec-006-enterprise-agentic-control-plane.md][decision-dec-006-enterprise-agentic-control-plane])
- DEC-007 Provider Boundary and Single-Master Enforcement (Superseded; archived under
  [dec-007-provider-boundary-and-single-master-enforcement.md][decision-dec-007-provider-boundary-and-single-master-enforcement])

[decision-dec-002-architecture-tooling-structurizr]: archive/dec-002-architecture-tooling-structurizr.md
[decision-dec-005-superseded-sdd-tooling-selection]: archive/dec-005-superseded-sdd-tooling-selection.md
[decision-dec-006-enterprise-agentic-control-plane]: archive/dec-006-enterprise-agentic-control-plane.md
[decision-dec-007-provider-boundary-and-single-master-enforcement]: archive/dec-007-provider-boundary-and-single-master-enforcement.md
