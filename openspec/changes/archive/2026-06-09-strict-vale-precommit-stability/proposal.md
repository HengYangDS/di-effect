# Proposal: Strict Vale Pre-commit Stability

## Why

The strict CI lane rebuilt its Docker gate successfully but failed during `strict-vale-changed`
because pre-commit split full-repository Markdown input into multiple Vale batches. Pre-commit batch
serialization was not enough: the hook still delegated large-scope partitioning to pre-commit and
left Vale subprocess execution resource-sensitive even when the actual prose diagnostics were clean.

## What Changes

- Run `strict-vale-changed` as one canonical strict-audit invocation by disabling pre-commit filename
  passing for the hook.
- Keep the hook resource-serialized while leaving Vale scope selection to the strict-audit command.
- Add a config-policy regression test for the single-invocation contract.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-vale-precommit-batching; reuse=extend; change=strict Vale
  pre-commit execution must run as one canonical strict-audit invocation so full-lane validation does
  not spawn competing Vale processes over pre-commit file batches; facet:surface=cli;
  facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No relaxed Vale rules.
- No skipped strict audit lane.
- No separate Vale command surface outside `strict-audits`.

## Impact

- Strict CI should avoid SIGKILL failures caused by competing Vale batches.
- Ordinary local commits still use the fast-lane default; heavy full-lane validation runs the
  canonical strict audit once.
