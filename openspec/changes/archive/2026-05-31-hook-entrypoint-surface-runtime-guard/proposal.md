# Proposal: hook-entrypoint-surface-runtime-guard

## Why

Close the proof gap exposed by hosted Python portability lanes after the hook runtime-floor guard
change: githook entrypoint shape tests must understand the pre-import runtime guard, and standard
branch publication must run changed tests when governance-critical changes already trigger full
policy.

The previous hook runtime-floor guard change correctly made top-level Git hooks import the
dependency-light interpreter guard before importing `_hook.repo.loading`. Local focused tests
covered the new helper and the githook layout checker, and pre-push full policy passed. Hosted
portability jobs then failed in `di-effect test run --fast` because an older AST regression test
still asserted that `_hook.repo.loading` was the first top-level import.

This should not wait for remote CI. The canonical changed-test selector already routes direct
githook entrypoint edits to that AST regression, but the standard branch push path only ran changed
tests in strict mode. Governance-critical changes can therefore pass full policy locally while a
test-only structural contract first fails in hosted CI.

## What Changes

- Update the tracked githook entrypoint AST regression to encode the new runtime guard ordering.
- Make pre-push standard branch publication run changed tests when full-policy is triggered by
  governance-critical paths.
- Add focused regression coverage for that pre-push planning decision.
- Update proof-lane execution requirements so late hosted failures of this class move to the local
  pre-push stage.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=pre-push-governance-critical-test-closure; reuse=extend;
  change=standard branch publication runs changed tests whenever governance-critical changes trigger
  full policy.

## Non-Goals

- Running the full repository test suite on every local commit.
- Replacing hosted Python portability lanes.
- Adding a second githook entrypoint surface or forwarding wrapper.
