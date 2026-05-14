---
id: DEC-009-worktree-first-local-collaboration-and-gitlab-projection
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-04-07
decision_version: 1.4
decision_changed: 2026-05-14
record_reviewed: 2026-05-14
summary: Worktree-First Local Collaboration and GitLab Projection
supersedes: DEC-006, DEC-007
superseded_by:
links:
---

# DEC-009: Worktree-First Local Collaboration and GitLab Projection

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-04-07
- **Decision Version**: 1.4
- **Decision Change Date**: 2026-05-14
- **Record Review Date**: 2026-05-14
- **Supersedes**: DEC-006, DEC-007
- **Scope**: Collaboration workflow | Worktree parallelism | GitLab projection
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- `git worktree` is the canonical local parallel mutation substrate.
- GitLab is the canonical remote projection surface for review, CI, merge, and rebuild.
- `control_plane` is the only canonical active workflow authority.
- Writer isolation is lease-based and non-destructive; process presence is diagnostic only, and
  stale lease takeover records previous-owner evidence instead of terminating local processes.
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
- Stale lease takeover must validate the expired lease, force intent, and force note before any
  lease replacement, and the new lease plus acquisition event must record previous task, agent,
  checkout, branch, execution, TTL, age, path, and takeover kind.
- Worker specialization remains useful, but worker counts are dynamic and not fixed by architecture.

---

## Consequences

- Local parallelism remains strong while the semantic kernel becomes simpler.
- Remote collaboration and disaster rebuild remain available.
- Historical second-authority and fixed-seat assumptions must be pruned from active docs and
  tooling.
- Concurrent chats and local tools are not treated as disposable process state; coordination
  conflicts resolve through leases, worktrees, evidence, and explicit operator intent.

---

## Alternatives Considered

- Keep a second authority as canonical task authority (rejected: unnecessary second center).
- Keep fixed seat counts as architecture (rejected: overfit historical org shape).
- Make GitLab local execution truth (rejected: violates local-first runtime boundary).
- Treat every same-checkout agent process as a writer conflict (rejected: read-only chat/process
  presence is not mutation authority and should not force process termination).

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                             | Impact                                                                | Evidence                                                                                                                                                                                                           |
| ------- | ---------- | ------------ | ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1.4     | 2026-05-14 | Mechanized   | Mechanize stale-lease takeover evidence and non-destructive replacement.                    | Binds the ruling to enforcement, generated surfaces, or proof.        | openspec/specs/control-plane-coordination/spec.md#scenario-stale-lease-takeover-records-evidence-without-process-termination + tests/unit/di_effect_cli/test_lease_guardrails.py                                   |
| 1.3     | 2026-05-13 | Mechanized   | Mechanize non-destructive single-writer isolation and target-bound task-worktree bootstrap. | Binds the ruling to enforcement, generated surfaces, or proof.        | packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control.py + packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control_plane.py                      |
| 1.2     | 2026-05-13 | Amended      | Make worktree single-writer authority lease-based and non-destructive.                      | Changes active ruling while preserving the decision identity.         | openspec/specs/proof-lane-execution/spec.md#scenario-active-writer-leases-are-the-blocking-authority + openspec/specs/proof-lane-execution/spec.md#scenario-remediation-guidance-avoids-unsafe-process-termination |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and versioning                                                       | Changes active ruling while preserving the decision identity.         | frontmatter + [Decision Change Ledger](#decision-change-ledger)                                                                                                                                                    |
| 1.0     | 2026-04-07 | Accepted     | Initial collaboration decision                                                              | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                                                                                                                                                                        |
