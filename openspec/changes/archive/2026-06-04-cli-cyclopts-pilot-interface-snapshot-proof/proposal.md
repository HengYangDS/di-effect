# Proposal: CLI Cyclopts Pilot Interface Snapshot Proof

---

## Why

The JSON-rendering Cyclopts leaf migration updated the CLI framework authority and registry, but
pre-push changed tests exposed one missing local proof: the CLI framework interface snapshot test
still expected the previous Cyclopts pilot command tuple.

That failure was correctly caught before publication. This change records the missing proof lane so
future Cyclopts pilot additions cannot update only the policy loader snapshot while leaving the CLI
framework interface test stale.

## What Changes

- Add `repo.check.quality.json-rendering` to the CLI framework interface pilot tuple expectation.
- Add runtime-readiness coverage that Cyclopts pilot command-set changes must keep both the policy
  loader snapshot and CLI framework interface snapshot aligned.

## Non-Goals

- No additional CLI migration.
- No command registry, help lock, or runtime behavior change.
- No change to the global Typer/Cyclopts decision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-pilot-interface-snapshot; reuse=extend; change=Cyclopts
  pilot command-set changes MUST keep CLI framework interface snapshot proof aligned with the
  tracked pilot authority.
