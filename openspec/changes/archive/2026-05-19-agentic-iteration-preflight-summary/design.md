# Design: agentic-iteration-preflight-summary

## Decision

Add a bounded `iteration_preflight` object inside the existing `promotion_readiness` capsule ref. It
is computed from already-loaded data:

- the fail-closed promotion-readiness payload built with `run_checks=false`;
- the latest promotion-readiness proof freshness ref; and
- the host environment summary already present in the promotion-readiness payload.

The derived object reports `strict_push_ready=true` only when either explicit promotion readiness is
ready in the payload or the latest proof is fresh, passed, promotion-ready, and the only remaining
payload blocker is `strict-readiness-checks-not-run`.

## Boundary

`iteration_preflight` is not a proof runner and not a mutation gate. It is a compact agent-facing
decision aid for the current local state. The execution capsule still does not execute providers,
proof commands, branch operations, OpenSpec mutations, rollback, or artifact writes.

Host environment issues are split by readiness: if the canonical env fields are ready, auxiliary
doctor output is surfaced as non-blocking issue text; if canonical env fields are not ready, the
same bounded issue list remains blocking and the next action points to `di-effect env apply`.

## Evidence Plan

- Focused unit tests cover fresh-proof strict-push readiness, stale proof blocking, and non-blocking
  auxiliary host-env drift.
- Existing promotion-readiness proof tests continue to prove proof freshness and fail-closed
  semantics.
- The OpenSpec archive and generated artifact checks prove lifecycle closure.
