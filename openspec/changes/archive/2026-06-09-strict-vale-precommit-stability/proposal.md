# Proposal: Strict Vale Pre-commit Stability

## Why

The strict CI lane rebuilt its Docker gate successfully but failed during `strict-vale-changed`
because pre-commit split full-repository Markdown input into multiple concurrent Vale batches. One
Vale subprocess was killed while the other batches reported zero prose findings, making the proof
lane resource-sensitive instead of deterministically validating prose quality.

## What Changes

- Serialize the `strict-vale-changed` pre-commit hook batches.
- Keep the hook file-scoped so ordinary changed-file execution remains narrow.
- Add a config-policy regression test for the serial execution contract.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-vale-precommit-batching; reuse=extend; change=strict Vale
  pre-commit execution must serialize pre-commit batches so full-lane validation does not spawn
  competing Vale processes over large Markdown scopes; facet:surface=cli;
  facet:lifecycle=validation;
  facet:authority=repo-local

## Non-Goals

- No relaxed Vale rules.
- No skipped strict audit lane.
- No replacement of changed-file scoping with a separate full-scope command.

## Impact

- Strict CI should avoid SIGKILL failures caused by concurrent Vale batches.
- Local changed-file pre-commit behavior stays file-scoped.
