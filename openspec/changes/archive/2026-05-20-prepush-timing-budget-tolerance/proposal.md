# Pre-Push Timing Budget Tolerance

## Summary

Keep strict pre-push timing budgets enforceable, but stop failing otherwise successful proof runs
for sub-threshold scheduler jitter.

## Why

The latest strict push ran all quality, policy, template, and changed-test gates successfully, then
failed because serial hook timing measured `120.10s` against a `120.00s` budget. That creates
avoidable back-and-forth: the repository proof is good, but a 0.10 second measurement wobble forces
another full strict push attempt.

## What Changes

- Treat hook timing budgets as violated only when elapsed time exceeds the configured budget by more
  than the governed jitter tolerance.
- Keep strict hook timing enforcement for material overruns so real performance regressions still
  fail.
- Cover the tolerance with focused unit tests against the tracked hook timing helper.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-timing; reuse=extend; change=strict push timing
  budgets must ignore bounded scheduler jitter while still failing material overruns
