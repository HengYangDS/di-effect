# Proposal: Pre-Push Agent Harness Help Contract

---

## Why

Protected branch publication failed because the agent-harness governance check command was present
on the command plane but absent from the tracked CLI help contract lock. Public command help
projections must stay synchronized with command-plane inventory before remote publication.

## What Changes

- Refresh `resources/locks/cli-help-contract.lock.json` with
  `di-effect repo check cli help-contract --write`.
- Record the agent-harness command help projection requirement in the runtime-readiness spec.

## Non-Goals

- No command behavior change.
- No new command-plane authority.
- No CLI framework migration in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=agent-harness-help-contract; reuse=extend; change=CLI help contract
  lock includes newly registered governance command surfaces before protected branch publication.
