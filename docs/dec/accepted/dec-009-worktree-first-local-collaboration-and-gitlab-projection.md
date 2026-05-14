---
id: DEC-009-worktree-first-local-collaboration-and-gitlab-projection
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-04-07
decision_version: 1.3
decision_changed: 2026-05-13
record_reviewed: 2026-05-13
summary: Worktree-First Local Collaboration and GitLab Projection
supersedes: DEC-006, DEC-007
superseded_by:
links:
---

# DEC-009: Worktree-First Local Collaboration and GitLab Projection

- **Record Review Date**: 2026-05-13
- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-04-07
- **Decision Version**: 1.3
- **Decision Change Date**: 2026-05-13
- **Supersedes**: DEC-006, DEC-007
- **Scope**: Collaboration workflow | Worktree parallelism | GitLab projection
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- `git worktree` is the canonical local parallel mutation substrate.
- GitLab is the canonical remote projection surface for review, CI, merge, and rebuild.
- `control_plane` is the only canonical active workflow authority.
- Writer isolation is lease-based and non-destructive; process presence is diagnostic only.
- Fixed seat counts are not canonical architecture.

---

## Context

The repository needs strong local-first parallelism and durable remote collaboration, but the
historical second-authority + fixed-seat model overfit one coordination shape and introduced
avoidable semantic residue.

---

## Decision

- Tracked parallel local work happens in linked `task/*` worktrees.
- The primary checkout on `dev` remains the coordination and integration root.
- Remote publication happens only through `submit/*`.
- GitLab remains the remote projection surface.
- No second-authority residue is canonical.
- A same-checkout process is not writer ownership. The blocking writer authority is a non-stale
  control-plane task lease bound to that checkout root.
- Single-writer checks and guardrails must not terminate local app-server, IDE, terminal, or chat
  processes. Stale lease takeover is explicit and lease-scoped.
- Worker specialization remains useful, but worker counts are dynamic and not fixed by architecture.

---

## Consequences

- Local parallelism remains strong while the semantic kernel becomes simpler.
- Remote collaboration and disaster rebuild remain available.
- Historical second-authority and fixed-seat assumptions must be pruned from active docs and
  tooling.

---

## Alternatives Considered

- Keep a second authority as canonical task authority (rejected: unnecessary second center).
- Keep fixed seat counts as architecture (rejected: overfit historical org shape).
- Make GitLab local execution truth (rejected: violates local-first runtime boundary).
- Treat every same-checkout agent process as a writer conflict (rejected: read-only chat/process
  presence is not mutation authority and should not force process termination).

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                             | Evidence                                                                                                                                                                                                           |
| ------- | ---------- | ------------ | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1.3     | 2026-05-13 | Mechanized   | Mechanize non-destructive single-writer isolation and target-bound task-worktree bootstrap. | packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/commands.py                                                                                                                        |
| 1.2     | 2026-05-13 | Amended      | Make worktree single-writer authority lease-based and non-destructive.                      | openspec/specs/proof-lane-execution/spec.md#scenario-active-writer-leases-are-the-blocking-authority + openspec/specs/proof-lane-execution/spec.md#scenario-remediation-guidance-avoids-unsafe-process-termination |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and versioning                                                       | frontmatter + [Decision Change Ledger](#decision-change-ledger)                                                                                                                                                    |
| 1.0     | 2026-04-07 | Accepted     | Initial collaboration decision                                                              | [Context](#context) + [Decision](#decision)                                                                                                                                                                        |
