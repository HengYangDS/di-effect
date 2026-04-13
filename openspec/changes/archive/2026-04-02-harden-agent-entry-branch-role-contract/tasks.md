# Tasks: Harden agent entry branch-role contract

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-02

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the repository already single-sources branch publication roles in branch-promotion
  policy and hooks, so the required fix is entry-contract hardening rather than a second policy
  implementation.

______________________________________________________________________

## Implementation

- [x] 1.1 Elevate local-only branch-role guidance into the tracked agent entrypoints.
- [x] 1.2 Extend thin host adapters so they mirror the same branch-role contract instead of
  reintroducing a weaker workflow dialect.
- [x] 1.3 Update contributor-facing docs so remote review is described as `submit/*` materialization,
  not direct publication of `task/*` or `integration/*`.

______________________________________________________________________

## Validation

- [x] 2.1 Make the agent-guide contract check whitespace-tolerant so wrapped Markdown still satisfies
  the same semantic marker contract.
- [x] 2.2 Run targeted contract and branch-promotion tests for the hardened guidance.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the branch-role contract hardening is landed.
