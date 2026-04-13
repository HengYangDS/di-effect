# Tasks: Refresh cached shadow runtime

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm repeated Docker shadow setup and container exec indirection are the bottlenecks worth addressing.
- [x] 0.2 Route the behavior to `proof-lane-execution` instead of creating a parallel runtime capability.
- [x] 0.3 Record the cached-root refresh and fallback boundary in design.md.

______________________________________________________________________

## Implementation

- [x] 1.1 Add package-owned Docker exec helpers for container-id based gate invocation.
- [x] 1.2 Add repo-local shadow state and transfer helpers for cached shadow roots.
- [x] 1.3 Update shadow materialization and hook execution to refresh cached roots before reuse and fall back to full materialization on mismatch.
- [x] 1.4 Extend targeted unit coverage for cached shadow roots, refresh behavior, and direct Docker exec assembly.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest coverage for the changed hook/runtime surfaces.
- [x] 2.2 Validate the new OpenSpec change and rerun `python -m scripts.run.run_policy --mode fast --changed-only`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after integration lands and the live proof-lane spec is ready for sync.
