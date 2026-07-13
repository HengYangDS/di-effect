# Design: Integration Mutation Signing Isolation

---

## Context

Task closeout replays commits in a dedicated integration worktree and already routes those internal
mutations through an empty hooks directory. Global `commit.gpgsign=true` applies after that hook
isolation and can make Git require unavailable host signing state for synthetic replay commits.

---

## Goals / Non-Goals

**Goals:**

- Make internal replay and promotion mutations deterministic under global signing defaults.
- Keep the bypass process-local and coupled to the existing `disable_hooks=True` boundary.

**Non-Goals:**

- Alter global, repository, or user signing policy.
- Broaden the bypass to ordinary Git commands or remote publication.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - proposal, design, delta specification, tasks, strict validation, and archive lifecycle.

- Repo-local extensions retained:

  - the `disable_hooks` runtime seam expresses the repository's internal integration mutation
    boundary.

- Rejected parallel workflow:

  - a global signing toggle or a separate unsigned-closeout command would duplicate authority and
    weaken developer-facing signing behavior.

---

## Decisions

- Add `-c commit.gpgsign=false` only when the runtime already receives `disable_hooks=True`.
- Keep the hooks-path override in the same command prefix so both overrides are visible in one
  testable internal-mutation contract.
- Extend `control-plane-coordination`; it already owns dedicated integration worktree replay and
  promotion behavior, so no new capability is needed.

---

## Risks / Trade-offs

- Internal commits are intentionally unsigned. Mitigation: the override is confined to the existing
  internal hook-isolation call sites and ordinary commands receive no override.
- Command ordering could drift. Mitigation: focused runtime and integration command-shape tests.

---

## Migration Plan

- Add the failing command-shape regression.
- Add the scoped runtime override and rerun focused tests.
- Re-run the blocked local closeout under `commit.gpgsign=true`.
- Archive only after strict OpenSpec and local closeout evidence pass.

---

## Open Questions

- None. The bounded runtime seam provides the required policy boundary.
