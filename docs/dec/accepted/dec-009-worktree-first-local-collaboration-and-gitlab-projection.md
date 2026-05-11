---
id: DEC-009-worktree-first-local-collaboration-and-gitlab-projection
status: accepted
owner: architecture-committee
date: 2026-04-07
updated: 2026-04-07
summary: Adopt worktree-first local collaboration, GitLab remote projection, and remove second-authority/fixed-seat canonical semantics.
supersedes:
  - DEC-006-enterprise-agentic-control-plane
  - DEC-007-provider-boundary-and-single-master-enforcement
superseded_by:
links:
  - docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  - rules/agents/coordination.md
---

# Worktree-First Local Collaboration and GitLab Projection

- **Last Updated**: 2026-04-07
- **Status**: Accepted
- **Reference map**: [DEC Index](../README.md)

## Summary

- `git worktree` is the canonical local parallel mutation substrate.
- GitLab is the canonical remote projection surface for review, CI, merge, and rebuild.
- `control_plane` is the only canonical active workflow authority.
- Fixed seat counts are not canonical architecture.

---

## Context

The repository needs strong local-first parallelism and durable remote collaboration, but the
historical second-authority + fixed-seat model overfit one coordination shape and introduced
avoidable semantic residue.

---

---

## Decision

- Tracked parallel local work happens in linked `task/*` worktrees.
- The primary checkout on `dev` remains the coordination and integration root.
- Remote publication happens only through `submit/*`.
- GitLab remains the remote projection surface.
- No second-authority residue is canonical.
- Worker specialization remains useful, but worker counts are dynamic and not fixed by architecture.

---

## Consequences

- Local parallelism remains strong while the semantic kernel becomes simpler.
- Remote collaboration and disaster rebuild remain available.
- Historical second-authority and fixed-seat assumptions must be pruned from active docs and
  tooling.

---

---

## Alternatives Considered

- Keep a second authority as canonical task authority (rejected: unnecessary second center).
- Keep fixed seat counts as architecture (rejected: overfit historical org shape).
- Make GitLab local execution truth (rejected: violates local-first runtime boundary).
