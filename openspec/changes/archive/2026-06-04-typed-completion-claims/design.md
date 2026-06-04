# Design: typed-completion-claims

---

## First Principles

Completion is not state; it is a claim over evidence. In this repository, durable evidence already
flows through TAO, OpenSpec, transition capsules, closeout plans, proof commands, branch role rules,
and retained CI evidence. A harness layer should compress those facts into actionable judgments
without inventing a second source of truth.

The current gap is not that the repository lacks process. The gap is that consumers can see
`closeout_ready` but cannot tell which completion claim it satisfies. Local closeout readiness means
"this task has a complete local closeout contract." It does not mean "the work has been published
and externally re-proven."

---

## Decision

Add `completion_claims` to the task convergence profile as a read-only projection. Each claim is a
small typed payload:

- `claim_type`: stable machine token.
- `ready`: whether this exact claim is satisfied by available evidence.
- `proof_refs`: existing proof command or evidence references that support the claim.
- `blocking_gaps`: missing facts that block the claim.
- `stronger_claims_not_satisfied`: stronger completion claims that remain false when this claim is
  true.

Initial claims:

- `local_task_complete`: true only when the existing closeout plan reports `closeout_ready`.
- `publication_complete`: false until explicit publication and freshness proof is connected.

---

## Rationale

This preserves single authority because closeout readiness still comes from the closeout plan. The
new field only names the kind of completion that readiness supports.

This is also intentionally destructive toward vague harness abstractions. A generic "agent harness"
registry would duplicate OpenSpec, skills, MCP, and command-plane policy. Typed claims are smaller
and closer to the repository's real invariant: every agent-facing judgment must say which evidence
it is judging, what claim type it satisfies, and what stronger claim is still unsatisfied.

---

## Follow-On Shape

Subsequent scoped changes can wire `publication_complete` to existing branch-role, submit-branch,
remote CI, and freshness evidence. They can also add more claim types if the evidence model demands
it. Those changes should remain claim projections over canonical facts rather than introducing a
parallel harness control plane.
