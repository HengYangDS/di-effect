---
Status: stable
Date: 2026-04-14
---

# Tooling and Process Decisions (DEC)

- **Last Updated**: 2026-04-21
- **Status**: Active
- **Reference map**: [Docs Index](../README.md)

DEC records govern durable operational, tooling, collaboration, and projection choices after Tao,
subject ownership, and architecture have already been resolved.

DEC records are **not** Architecture Decision Records (ADR). ADRs cover kernel, runtime,
package-ontology, and other durable architecture constraints and live in
[`docs/adr/`](../adr/README.md). DECs do not own live behavior either; subject behavior and change
intent live in [`openspec/specs/README.md`](../../openspec/specs/README.md) and
[`openspec/changes/README.md`](../../openspec/changes/README.md).

Superseded records are kept under [`archive/`](archive/) and are not part of the default reading
order. New DECs should be created from the [DEC template](templates/dec-template.md).

## Boundary

Use the smallest authoritative surface that matches the change:

1. use `spec` when changing live behavior, contracts, acceptance semantics, or change closure;
1. escalate to `ADR` when changing kernel invariants, architecture boundaries, package ontology, or
   runtime truth;
1. use `DEC` when Tao and ADR already stand, but tooling, collaboration, projection, or operational
   policy still needs a durable ruling;
1. use a guide or runbook when no new durable decision is required.

The active highest-level collaboration DEC is
[DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md). It keeps
`git worktree` as the canonical local parallel substrate and GitLab as the remote projection surface
without turning either into a second truth center. The active command-plane convergence DEC is
[DEC-011](accepted/dec-011-single-command-plane-and-directive-driven-convergence.md). It collapses
public command authority onto `di-effect` and requires directive-driven contraction of governed
work.
