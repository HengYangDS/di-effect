# Design: Transition Advice Card Read Surface

---

## Context

The local filesystem runtime writes advice artifacts with deterministic `recommendations` rows.
`transition_workcell` and `transition_context_capsule` carry only `advice_refs`, which keeps those
handoff surfaces compact but leaves the next actionable row one file read away.

## Decisions

1. Add a read-only advice card projection in the transition profile-flow layer because it composes
   run payload refs with local artifact reads and does not belong in `di-effect-contracts`.
1. Keep advice artifacts as authority. The card copies bounded row fields and includes the source
   `advice_ref` for every row.
1. Select `replay-local-proof-command` as the preferred `next_action` when present, otherwise use
   the first available advice row. This keeps local proof replay before provider escalation.
1. Expose the card through `transition workcell --advice` so operators keep one compact handoff
   command instead of learning another surface for the same profile.
1. Fail closed into `missing-advice-refs`, `unreadable`, or `empty` statuses instead of inventing
   actions when refs or rows are unavailable.

## Boundaries

- The advice card is a projection only.
- It does not mutate advice artifacts or transition payloads.
- It does not authorize provider execution, provider persistence, mutation, rollback, block mode, or
  auto mode.
- It remains current-runtime-safe and uses existing JSON loading helpers.

## Proof Plan

- Add focused tests for advice-card projection, next-action selection, and CLI summary output.
- Run profile-flow tests plus ruff, mypy, ty, runtime-floor, OpenSpec, markdown, and whitespace
  checks.
