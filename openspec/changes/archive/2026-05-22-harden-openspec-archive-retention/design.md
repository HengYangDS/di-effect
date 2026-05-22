# Design: Harden OpenSpec Archive Retention

---

## Boundary

The official OpenSpec CLI remains the lifecycle authority for creating, validating, applying, and
archiving changes. The repo-local wrapper is the command-plane boundary around that authority and
may add post-mutation validation when repository invariants are at risk.

The live-spec retention invariant has one implementation:
`di-effect repo openspec check live-spec-diff`. The archive wrapper and policy catalog both invoke
that existing guard rather than reimplementing diff parsing.

## Approach

1. Detect successful `official archive` invocations at the wrapper boundary.
1. After emitting upstream output, run the registered command-plane tool
   `repo.openspec.check.live-spec-diff`.
1. Return the guard's exit code if it fails; otherwise return the upstream archive success code.
1. Add the same tool to the governance policy catalog near `Check spec deltas`, because both checks
   guard OpenSpec requirement integrity from different directions.
1. Treat removal or rename authorization as an exact second-level heading inside changed
   `openspec/changes/**/specs/**/spec.md` delta specs only.

This keeps trigger-time validation and policy-time validation DRY while avoiding a split authority:
OpenSpec archives; repo-local validation proves the resulting live specs did not silently drop
scenarios.

## Failure Semantics

If upstream archive fails, the wrapper returns the upstream exit code and does not run the guard. If
upstream archive succeeds but live-spec diff fails, the wrapper returns the guard failure. The
working tree is intentionally left intact so the contributor can restore accidentally removed
scenarios or add explicit removal or rename deltas.
