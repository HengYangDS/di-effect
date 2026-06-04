# Design: awareness-completion-claims

---

## Decision

Awareness task reports call the same `completion_claims_from_closeout_plan` helper used by status
JSON and task convergence profiles.

---

## Rationale

Awareness is an agent-facing read model, not a completion authority. Reusing the shared helper keeps
local completion, publication completion, proof refs, and gaps aligned across agent surfaces.

Publication completion treats unknown dirty-state inspection as `workspace_clean` missing. This is
deliberate: if the runtime cannot verify that the local worktree matches the public refs being
judged, it cannot honestly claim publication completion.
