# Design: CLI Cyclopts Governance Callback Metadata Fix

---

## Boundary

The fix stays in the existing opportunity discovery scope checker. It does not add another metadata
registry, wrapper, or compatibility layer.

## Decision

The active CLI callback for the migrated `residue-boundary` leaf is `run_command`; `run(args)` is
the runtime API used by tests and prepared command callers. Governance checks that inspect CLI
option defaults therefore need to inspect the callback, not the runtime API.

The checker uses `getattr(..., 'run_command', residue_boundary_check.run)` so older Typer-shaped
surfaces still have a fallback during local inspection, but a missing `include_tests` parameter now
returns `False`. That turns the failure into the existing policy issue path rather than an unhandled
`KeyError`.

## Proof

- The focused opportunity discovery scope test suite covers the current clean state.
- A new regression test monkeypatches a callback with `include_tests=False` and verifies the policy
  issue.
- Pre-push changed tests exercise this checker as part of the governance-critical changed scope.
