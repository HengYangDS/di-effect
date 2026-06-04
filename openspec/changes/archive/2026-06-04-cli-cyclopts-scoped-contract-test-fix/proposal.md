# Proposal: CLI Cyclopts Scoped Contract Test Fix

---

## Why

Remote Python portability lanes exposed a stale generic test contract: `rendering.json` was still in
the declared `ScopedIssueCheck main` test matrix after its public command moved to a Cyclopts app.
The migrated command still reuses the scoped issue-check lifecycle internally through
`_SCOPED_CHECK`, but its public `main` is intentionally no longer a `ScopedIssueCheck` instance.

## What Changes

- Remove `rendering.json` from the generic declared scoped-issue `main` matrix.
- Add a JSON-rendering Cyclopts entrypoint test that proves public `main` still passes changed-scope
  args to the scoped lifecycle.
- Record runtime-readiness coverage for the split between Cyclopts public entrypoints and shared
  scoped-check lifecycle declarations.

## Non-Goals

- No runtime behavior change.
- No command registry or CLI framework authority change.
- No rollback to the old `main = ScopedIssueCheck(...)` surface.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-scoped-lifecycle-proof; reuse=extend; change=Cyclopts
  migrations that reuse scoped issue-check lifecycle internally MUST keep public-entrypoint tests
  separate from legacy `main`-is-declaration tests.
