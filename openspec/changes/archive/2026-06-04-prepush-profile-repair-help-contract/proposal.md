# Proposal: Pre-Push Profile Repair Help Contract

---

## Why

Protected branch publication failed because `di-effect repo openspec profile-repair plan` was
registered on the command plane but missing from the tracked CLI help contract lock. The command was
already runnable; the stale surface was the generated public-help projection.

## What Changes

- Refresh `resources/locks/cli-help-contract.lock.json` with
  `di-effect repo check cli help-contract --write`.
- Record the profile-repair command help projection requirement in the runtime-readiness spec.

## Non-Goals

- No command behavior change.
- No new command-plane authority.
- No CLI framework migration in this batch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=profile-repair-help-contract; reuse=extend; change=CLI help contract
  lock includes newly registered OpenSpec profile-repair command surfaces before protected branch
  publication.
