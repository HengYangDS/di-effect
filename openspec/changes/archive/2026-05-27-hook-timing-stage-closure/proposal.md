# Proposal: Hook Timing Stage Closure

## Why

The previous hook timing evidence parser closed a budget-overrun residual when any subsequent
parseable hook row had `budget_exceeded=false`. That is too coarse for stage-specific timing facts.

A standard pre-push branch-publication path can record `budget_exceeded=false` with
`stage_seconds.policy_full=0.0` because full policy did not run. That clean fast-path row must not
close an earlier `policy_full` budget residual. Otherwise the skill discovery loop hides an unproven
quality-gate feedback cost problem.

## What Changes

- Make hook timing residual closure stage-aware.
- Keep the existing append-only JSONL evidence stream and bounded readers.
- Preserve the current behavior that a subsequent clean row closes a residual only when it includes
  positive timing evidence for every previously violated stage.
- Add proof tests and a live spec scenario for skipped-stage clean rows.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=hook-timing-evidence; reuse=extend; change=hook timing residual
  closure must require positive timing evidence for the previously violated stage;
  facet:surface=skills; facet:lifecycle=validation

## Non-Goals

- No new skill, proof ledger, storage backend, or policy engine.
- No hook budget changes.
- No attempt to optimize full policy timing in this change.

## Impact

- `skill-scan` may keep reporting a quality-gate timing residual until a subsequent hook row proves
  the same violated stage ran within budget.
- Fast-path hook success remains useful evidence, but it no longer proves skipped stages healthy.
